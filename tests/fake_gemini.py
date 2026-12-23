"""A tiny fake version of Gemini, used ONLY by the tests.

It lets us test our own code without an API key, internet or cost. It does not
tell us anything about the quality of the real AI answers: for that, use
eval/run_eval.py with a real key.
"""

import hashlib
import json
import math
import re

import config

# Common words that say nothing about the topic of a question.
STOP_WORDS = set(
    "a an and are be before does during for from how i in is it many of on or "
    "remember should the to was what when which who with".split()
)


def _embed(text: str) -> list[float]:
    """Give texts that share words similar vectors (a "bag of words")."""
    vector = [0.0] * config.EMBEDDING_SIZE
    vector[0] = 0.001  # Avoids a vector of zeros when no useful word is left.
    for word in re.findall(r"[a-z]+", text.lower()):
        if word not in STOP_WORDS:
            # The hash picks a fixed place in the vector for each word.
            place = int(hashlib.md5(word.encode()).hexdigest(), 16)
            vector[place % config.EMBEDDING_SIZE] += 1.0
    length = math.sqrt(sum(value * value for value in vector))
    return [value / length for value in vector]


def embed_documents(texts: list[str]) -> list[list[float]]:
    return [_embed(text) for text in texts]


def embed_query(question: str) -> list[float]:
    return _embed(question)


def generate_raw_json(prompt: str, system: str, schema: type) -> str:
    """Return a fixed but valid reply for each kind of request."""
    if schema.__name__ == "QAReply":
        first_excerpt = prompt.split("[Excerpt 1]\n")[1].split("\n\n")[0]
        wants_arabic = "Egyptian Arabic" in prompt
        reply = {
            "found": True,
            "answer": "FAKE ANSWER: " + first_excerpt[:150],
            "source_numbers": [1],
            "arabic_explanation": (
                "العزل (Isolation): يعني نخلّي مكان الشغل ناشف ونضيف.\n"
                "المشبك (Clamp): حتة معدن بتمسك الـ rubber dam حوالين السنة."
                if wants_arabic
                else ""
            ),
        }
    elif schema.__name__ == "Quiz":
        count = int(re.search(r"exactly (\d+)", prompt).group(1))
        reply = {
            "questions": [
                {
                    "question": f"FAKE QUESTION {number}: which option is right?",
                    "options": ["Right one", "Wrong A", "Wrong B", "Wrong C"],
                    "correct_index": 0,
                    "explanation": "The lecture says so on this page.",
                    "page": 1,
                }
                for number in range(1, count + 1)
            ]
        }
    else:  # Checklist
        reply = {
            "found": True,
            "title": "Fake procedure",
            "steps": [
                {"text": f"Fake step {number}", "page": 3} for number in range(1, 5)
            ],
        }
    return json.dumps(reply, ensure_ascii=False)


def install(monkeypatch, tmp_path) -> None:
    """Replace the real Gemini functions, and use a temporary database."""
    from src import indexer, llm

    monkeypatch.setattr(llm, "embed_documents", embed_documents)
    monkeypatch.setattr(llm, "embed_query", embed_query)
    monkeypatch.setattr(llm, "generate_raw_json", generate_raw_json)
    # The fake vectors only compare words, so their distances are larger.
    monkeypatch.setattr(config, "MAX_DISTANCE", 0.75)
    monkeypatch.setattr(config, "CHROMA_DIR", tmp_path / "chroma_db")
    indexer._get_database.cache_clear()
