"""The only file that talks to Google Gemini.

Keeping all API calls here means the rest of the project does not need to know
how Gemini works, and the tests can replace these functions with fake ones.
"""

import time
from functools import lru_cache
from typing import Callable

import httpx
from google import genai
from google.genai import errors, types

import config


class LLMError(Exception):
    """A Gemini problem with a message that is safe to show to the student."""


@lru_cache(maxsize=2)
def _create_client(api_key: str) -> genai.Client:
    """Create the Gemini client once per key and reuse it."""
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=config.REQUEST_TIMEOUT * 1000,  # Gemini wants milliseconds
            # The library must not retry by itself: we do it below.
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def _get_client() -> genai.Client:
    """Return the client, or explain how to add the missing key."""
    api_key = config.get_api_key()
    if not api_key:
        raise LLMError(
            "The Gemini API key is missing. Copy .env.example to .env, put your "
            "key in it, then try again. (Online: add it to the app's Secrets.)"
        )
    return _create_client(api_key)


def _friendly_message(error: errors.APIError) -> str:
    """Turn a technical Gemini error into a sentence a student understands."""
    if error.code in (401, 403) or "api key" in str(error).lower():
        return "Gemini did not accept the API key. Check GEMINI_API_KEY in .env."
    if error.code == 404:
        return (
            "Gemini does not know this model name. Update the model names in "
            "config.py."
        )
    if error.code == 429:
        return (
            "The Gemini usage limit was reached. Wait a minute and try again. "
            "If it keeps happening, the daily free limit may be finished."
        )
    if error.code and error.code >= 500:
        return "Gemini is busy right now. Please try again in a moment."
    return f"Gemini could not handle this request (error {error.code})."


def _call_with_retries(request: Callable, models: list[str]):
    """Run request(model) and try again if the problem is probably temporary.

    With two models in the list, the tries switch between them: first, second,
    first, second. When one model is busy, the other one often works.
    """
    for attempt in range(config.MAX_ATTEMPTS):
        is_last_attempt = attempt == config.MAX_ATTEMPTS - 1
        model = models[attempt % len(models)]
        try:
            return request(model)
        except errors.APIError as error:
            # 429 = too many requests, 5xx = a problem on Google's side.
            # Other errors (such as a wrong key) will not fix themselves.
            temporary = error.code == 429 or (error.code or 0) >= 500
            if is_last_attempt or not temporary:
                raise LLMError(_friendly_message(error)) from error
        except httpx.HTTPError as error:
            if is_last_attempt:
                raise LLMError(
                    "We could not reach Gemini. Check your internet connection "
                    "and try again."
                ) from error
        time.sleep(config.RETRY_WAITS[attempt])


# ---------------------------------------------------------------------------
# Text generation
# ---------------------------------------------------------------------------
def generate_raw_json(prompt: str, system: str, schema: type) -> str:
    """Ask Gemini for an answer in JSON that follows a Pydantic schema."""
    client = _get_client()
    response = _call_with_retries(
        lambda model: client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        ),
        models=[config.CHAT_MODEL, config.BACKUP_CHAT_MODEL],
    )
    # The text can be empty, for example when a safety filter blocks the reply.
    if not response.text:
        raise LLMError("Gemini sent an empty reply. Try to rephrase and retry.")
    return response.text


def generate_validated(prompt: str, system: str, schema: type, validate: Callable):
    """Get JSON from Gemini and check it. If it is bad, retry exactly once.

    validate(raw_json) must return the clean result, or raise ValueError.
    (Pydantic's ValidationError is also a ValueError.)
    """
    raw_json = generate_raw_json(prompt, system, schema)
    try:
        return validate(raw_json)
    except ValueError as error:
        # Tell the model what was wrong, so the second try can fix it.
        retry_prompt = (
            f"{prompt}\n\nYour previous reply was rejected because: {error}\n"
            "Reply again and fix this problem."
        )

    raw_json = generate_raw_json(retry_prompt, system, schema)
    try:
        return validate(raw_json)
    except ValueError as error:
        raise LLMError(
            "The AI reply was not in the right format, even after a second try. "
            "Please try again."
        ) from error


# ---------------------------------------------------------------------------
# Embeddings (turning text into numbers that represent its meaning)
# ---------------------------------------------------------------------------
def _embed(texts: list[str]) -> list[list[float]]:
    """Return one embedding vector for each text."""
    client = _get_client()
    vectors = []
    for start in range(0, len(texts), config.EMBEDDING_BATCH_SIZE):
        batch = texts[start : start + config.EMBEDDING_BATCH_SIZE]
        # Each text must be its own Content object. If we pass plain strings,
        # gemini-embedding-2 merges all of them into ONE vector.
        contents = [types.Content(parts=[types.Part(text=text)]) for text in batch]
        response = _call_with_retries(
            lambda model: client.models.embed_content(
                model=model,
                contents=contents,
                config=types.EmbedContentConfig(
                    output_dimensionality=config.EMBEDDING_SIZE
                ),
            ),
            # No backup here: vectors of different models cannot be compared.
            models=[config.EMBEDDING_MODEL],
        )
        vectors.extend(item.values for item in response.embeddings or [])

    # Safety check: a missing vector would link text to the wrong page.
    if len(vectors) != len(texts):
        raise LLMError("Gemini did not process the whole lecture. Please try again.")
    return vectors


# gemini-embedding-2 has no "task type" setting. Google's docs say to write the
# task at the start of the text instead, with one format for documents and
# another for questions.
def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed the lecture chunks."""
    return _embed([f"title: none | text: {text}" for text in texts])


def embed_query(question: str) -> list[float]:
    """Embed the student's question."""
    return _embed([f"task: search result | query: {question}"])[0]
