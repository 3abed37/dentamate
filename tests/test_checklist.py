"""Tests for the checklist validation and the text download."""

import json

import pytest

from src import checklist


def checklist_json(**changes) -> str:
    reply = {
        "found": True,
        "title": "Removal",
        "steps": [{"text": "Cut the rubber", "page": 4}],
    }
    reply.update(changes)
    return json.dumps(reply)


def test_valid_checklist_is_accepted():
    result = checklist.validate_checklist(checklist_json(), valid_pages={4})
    assert result["steps"][0]["page"] == 4


@pytest.mark.parametrize(
    "bad_json",
    [
        "not json",
        checklist_json(steps=[]),
        checklist_json(steps=[{"text": "", "page": 4}]),
        checklist_json(steps=[{"text": "Cut", "page": 9}]),
    ],
)
def test_bad_checklist_is_rejected(bad_json):
    with pytest.raises(ValueError):
        checklist.validate_checklist(bad_json, valid_pages={4})


def test_steps_are_dropped_when_the_procedure_is_not_in_the_lecture():
    result = checklist.validate_checklist(checklist_json(found=False), {4})
    assert result == {"found": False, "title": "", "steps": []}


def test_download_text_has_numbers_pages_and_disclaimer():
    data = json.loads(checklist_json())
    text = checklist.checklist_to_text(data, "lecture.pdf")
    assert "[ ] 1. Cut the rubber (page 4)" in text
    assert "Study aid only" in text
