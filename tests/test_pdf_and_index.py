"""Tests for reading PDFs, chunking and storing them."""

import pymupdf
import pytest

import config
from src import indexer, llm, pdf_loader


def make_pdf(page_texts: list[str]) -> bytes:
    """Create a small PDF in memory, one page per text."""
    document = pymupdf.open()
    for text in page_texts:
        document.new_page().insert_text((72, 72), text)
    return document.tobytes()


def test_loader_keeps_page_numbers(sample_pdf):
    pages, page_count = pdf_loader.load_pages(sample_pdf)
    assert page_count == 4
    assert [page["page"] for page in pages] == [1, 2, 3, 4]
    assert "Clamp forceps" in pages[1]["text"]


def test_empty_page_does_not_shift_the_next_page_number():
    pages, page_count = pdf_loader.load_pages(make_pdf(["first", "", "third"]))
    assert page_count == 3
    assert [page["page"] for page in pages] == [1, 3]


def test_pdf_without_text_gives_a_clear_error():
    with pytest.raises(pdf_loader.PDFError, match="no readable text"):
        pdf_loader.load_pages(make_pdf([""]))


def test_damaged_file_gives_a_clear_error():
    with pytest.raises(pdf_loader.PDFError, match="could not open"):
        pdf_loader.load_pages(b"this is not a pdf")


def test_too_many_pages_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(config, "MAX_PAGES", 2)
    with pytest.raises(pdf_loader.PDFError, match="limit"):
        pdf_loader.load_pages(make_pdf(["a", "b", "c"]))


def test_chunks_are_small_and_lose_no_words():
    words = [f"word{number}" for number in range(1000)]
    chunks = indexer.split_text(" ".join(words))
    assert all(len(chunk) <= config.CHUNK_SIZE for chunk in chunks)
    all_text = " ".join(chunks).split()
    assert set(words) <= set(all_text)


def test_search_returns_the_right_page(collection):
    results = indexer.search(collection, "clamp forceps kit punch frame")
    assert results[0]["page"] == 2


def test_same_lecture_is_not_embedded_twice(collection, sample_pdf, monkeypatch):
    def fail(texts):
        raise AssertionError("The lecture was embedded again")

    monkeypatch.setattr(llm, "embed_documents", fail)
    pages, _ = pdf_loader.load_pages(sample_pdf)
    assert indexer.index_lecture(pages) == collection


def test_new_chunk_settings_use_a_new_collection(collection, sample_pdf, monkeypatch):
    monkeypatch.setattr(config, "CHUNK_SIZE", 600)
    pages, _ = pdf_loader.load_pages(sample_pdf)
    assert indexer.index_lecture(pages) != collection
