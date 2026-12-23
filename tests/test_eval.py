"""Tests for the automatic page check in the evaluation script."""

import pytest

from eval import run_eval


@pytest.mark.parametrize(
    "expected, cited, correct",
    [
        (2, [2], True),
        (2, [1, 2], True),
        (2, [3], False),
        (2, [], False),
        ([3, 4], [4], True),
        (None, [], True),    # Trap question, the app refused: good.
        (None, [1], False),  # Trap question, the app answered: bad.
    ],
)
def test_page_check(expected, cited, correct):
    assert run_eval.is_page_correct(expected, cited) is correct


def test_one_row_has_all_columns(fake_ai):
    row = run_eval.evaluate(
        {
            "question": "clamp forceps kit punch frame",
            "expected_answer": "x",
            "expected_page": 2,
            "lecture_file": "sample_data/sample_lecture.pdf",
        }
    )
    assert list(row) == run_eval.COLUMNS
    assert row["page_correct"] is True
    assert row["answer_correct"] == ""  # Left for a person to fill in.
