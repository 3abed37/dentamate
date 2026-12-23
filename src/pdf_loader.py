"""Step 1 of the pipeline: read the PDF text page by page.

We keep the page number next to every page's text, because every answer in
DentaMate must say which page it came from.
"""

import re

import pymupdf

import config


class PDFError(Exception):
    """A PDF problem with a message that is safe to show to the student."""


def clean_text(text: str) -> str:
    """Remove the extra spaces and empty lines that PDFs often contain."""
    text = re.sub(r"[ \t]+", " ", text)       # Many spaces -> one space
    text = re.sub(r" ?\n ?", "\n", text)       # No spaces around line breaks
    text = re.sub(r"\n{3,}", "\n\n", text)     # Many empty lines -> one
    return text.strip()


def load_pages(pdf_bytes: bytes) -> tuple[list[dict], int]:
    """Extract the text of a PDF.

    Returns two things:
      1. a list like [{"page": 1, "text": "..."}, ...] (pages without text are
         left out, but the other pages keep their real page numbers)
      2. the total number of pages in the PDF
    """
    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as error:  # PyMuPDF raises several different error types
        raise PDFError(
            "We could not open this file. It may be damaged or not a real PDF. "
            "Try exporting it as PDF again."
        ) from error

    # "with" closes the document for us, even if an error happens.
    with document:
        if document.needs_pass:
            raise PDFError(
                "This PDF is protected with a password. Remove the password "
                "and upload it again."
            )

        page_count = document.page_count
        if page_count > config.MAX_PAGES:
            raise PDFError(
                f"This PDF has {page_count} pages and the limit is "
                f"{config.MAX_PAGES}. Split it and upload one lecture at a time."
            )

        pages = []
        # start=1 because people count pages from 1, not from 0.
        for page_number, page in enumerate(document, start=1):
            # sort=True returns the text in reading order (top to bottom).
            text = clean_text(page.get_text(sort=True))
            if text:
                pages.append({"page": page_number, "text": text})

    if not pages:
        raise PDFError(
            "We found no readable text in this PDF. It is probably a scan or "
            "only pictures. Try a version where you can select the text with "
            "your mouse."
        )
    return pages, page_count
