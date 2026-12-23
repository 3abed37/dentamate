"""Tests for the quiz JSON validation and the "retry once" rule."""

import json

import pytest

from src import llm, quiz

PAGES = [{"page": 1, "text": "Text one"}, {"page": 2, "text": "Text two"}]


def quiz_json(**changes) -> str:
    """A valid quiz with one question. Pass a value to make it invalid."""
    question = {
        "question": "What does the frame do?",
        "options": ["Holds the sheet", "Cuts", "Rinses", "Polishes"],
        "correct_index": 0,
        "explanation": "The lecture says the frame holds the sheet.",
        "page": 2,
    }
    question.update(changes)
    return json.dumps({"questions": [question]})


def test_valid_quiz_is_accepted():
    questions = quiz.validate_quiz(quiz_json(), count=1, valid_pages={1, 2})
    assert questions[0]["page"] == 2


@pytest.mark.parametrize(
    "bad_json",
    [
        "this is not json",
        '{"questions": []}',
        quiz_json(options=["A", "B", "C"]),
        quiz_json(options=["A", "A", "B", "C"]),
        quiz_json(correct_index=4),
        quiz_json(page=99),
        quiz_json(question=" "),
    ],
)
def test_bad_quiz_is_rejected(bad_json):
    with pytest.raises(ValueError):
        quiz.validate_quiz(bad_json, count=1, valid_pages={1, 2})


def test_bad_reply_is_retried_once_then_works(monkeypatch):
    replies = ["broken", quiz_json()]
    monkeypatch.setattr(llm, "generate_raw_json", lambda *args: replies.pop(0))
    assert len(quiz.generate_quiz(PAGES, 1)) == 1
    assert replies == []  # Both replies were used.


def test_two_bad_replies_give_a_friendly_error(monkeypatch):
    calls = []
    monkeypatch.setattr(
        llm, "generate_raw_json", lambda *args: calls.append(1) or "broken"
    )
    with pytest.raises(llm.LLMError, match="right format"):
        quiz.generate_quiz(PAGES, 1)
    assert len(calls) == 2  # Exactly one retry, not more.


def test_shuffle_keeps_the_correct_answer():
    question = json.loads(quiz_json())["questions"][0]
    for _ in range(20):
        mixed = quiz.shuffle_options(question)
        assert mixed["options"][mixed["correct_index"]] == "Holds the sheet"


def test_long_lecture_is_sampled_from_start_to_end(monkeypatch):
    monkeypatch.setattr(quiz.config, "MAX_LECTURE_CHARS", 1000)
    pages = [{"page": number, "text": "x" * 100} for number in range(1, 41)]
    text = quiz.pages_to_text(pages)
    assert "[Page 1]" in text and "[Page 33]" in text
    assert len(text) <= 1000
