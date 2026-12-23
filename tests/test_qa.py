"""Tests for the most important rule: never answer from outside the lecture."""

import json

import pytest

from src import llm, qa


def fake_reply(monkeypatch, **changes):
    """Make the fake AI return a QA reply with the given values."""
    reply = {
        "found": True,
        "answer": "An answer",
        "source_numbers": [1],
        "arabic_explanation": "",
    }
    reply.update(changes)
    monkeypatch.setattr(llm, "generate_raw_json", lambda *args: json.dumps(reply))


def test_answer_has_the_page_and_the_source_text(collection):
    result = qa.answer_question(collection, "clamp forceps kit punch frame")
    assert result["found"] is True
    assert result["pages"] == [2]
    assert "Clamp forceps" in result["sources"][0]["text"]


def test_refuses_without_calling_the_ai_when_nothing_is_relevant(
    collection, monkeypatch
):
    def fail(*args):
        raise AssertionError("The AI must not be asked")

    monkeypatch.setattr(llm, "generate_raw_json", fail)
    result = qa.answer_question(collection, "football championship winner")
    assert result["found"] is False
    assert result["pages"] == []
    assert result["answer"] == qa.NOT_FOUND_MESSAGE


def test_refuses_when_the_ai_says_not_found(collection, monkeypatch):
    # The AI wrongly adds an answer. We must not show it.
    fake_reply(monkeypatch, found=False, answer="A guess", source_numbers=[])
    result = qa.answer_question(collection, "rubber dam inventor")
    assert result["found"] is False
    assert "guess" in result["answer"] and result["answer"] != "A guess"


@pytest.mark.parametrize("numbers", [[], [0], [99], [-1]])
def test_refuses_an_answer_without_a_real_source(collection, monkeypatch, numbers):
    fake_reply(monkeypatch, source_numbers=numbers)
    assert qa.answer_question(collection, "rubber dam clamp")["found"] is False


def test_prompt_contains_the_strict_rules_and_the_arabic_option():
    chunks = [{"page": 1, "text": "Some lecture text"}]
    assert "ONLY" in qa.SYSTEM_PROMPT and "Do NOT guess" in qa.SYSTEM_PROMPT
    assert "Some lecture text" in qa.build_prompt("q", chunks, False)
    assert "Egyptian Arabic" in qa.build_prompt("q", chunks, True)
    assert "Egyptian Arabic" not in qa.build_prompt("q", chunks, False)
