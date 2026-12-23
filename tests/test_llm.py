"""Tests for the retries and the backup model. No real request is sent."""

import pytest
from google.genai import errors

from src import llm


def api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"code": code, "message": "test"}})


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)


def test_busy_model_switches_to_the_backup():
    used = []

    def request(model):
        used.append(model)
        if model == "main":
            raise api_error(503)
        return "answer"

    assert llm._call_with_retries(request, ["main", "backup"]) == "answer"
    assert used == ["main", "backup"]


@pytest.mark.parametrize("code, tries", [(503, 4), (429, 4), (403, 1), (404, 1)])
def test_only_temporary_errors_are_retried(code, tries):
    used = []

    def request(model):
        used.append(model)
        raise api_error(code)

    with pytest.raises(llm.LLMError):
        llm._call_with_retries(request, ["main", "backup"])
    assert len(used) == tries
