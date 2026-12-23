"""Shared setup for all tests. Pytest reads this file automatically."""

import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent.parent
# Let the tests import config, src and fake_gemini from anywhere.
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(PROJECT_DIR / "tests"))

import fake_gemini  # noqa: E402  (must come after the path changes above)
from src import indexer, pdf_loader  # noqa: E402


@pytest.fixture
def sample_pdf() -> bytes:
    """The content of the sample lecture."""
    return (PROJECT_DIR / "sample_data" / "sample_lecture.pdf").read_bytes()


@pytest.fixture
def fake_ai(monkeypatch, tmp_path):
    """Use the fake Gemini and an empty temporary database in this test."""
    fake_gemini.install(monkeypatch, tmp_path)


@pytest.fixture
def collection(fake_ai, sample_pdf) -> str:
    """The sample lecture, already stored in the temporary database."""
    pages, _ = pdf_loader.load_pages(sample_pdf)
    return indexer.index_lecture(sample_pdf, pages)
