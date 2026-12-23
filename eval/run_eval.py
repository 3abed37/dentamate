"""Ask every question in eval/test_set.json and save the answers for review.

Run it from the project folder:  python eval/run_eval.py

It writes eval/results.csv. The page is checked automatically. The other
columns are empty, because a person must judge them.
WARNING: each run replaces results.csv. Rename your reviewed file first.

In test_set.json, "expected_page" is:
  - a page number, for example 3
  - a list, for example [3, 4], when any of these pages is acceptable
  - null for a "trap" question whose answer is NOT in the lecture
"""

import csv
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
PROJECT_DIR = EVAL_DIR.parent
# Let this script import config.py and the src folder.
sys.path.insert(0, str(PROJECT_DIR))

from src import indexer, pdf_loader, qa  # noqa: E402
from src.llm import LLMError  # noqa: E402

COLUMNS = [
    "question",
    "expected_answer",
    "model_answer",
    "expected_page",
    "cited_pages",
    "page_correct",
    # Filled in by hand:
    "answer_correct",
    "hallucination",
    "arabic_quality (1-5)",
    "notes",
]


def is_page_correct(expected_page, cited_pages: list[int]) -> bool:
    """Compare the cited pages with the expected page."""
    if expected_page is None:
        return cited_pages == []  # Trap question: refusing is correct.
    if isinstance(expected_page, int):
        expected_page = [expected_page]
    # Correct when at least one expected page was cited.
    return any(page in cited_pages for page in expected_page)


def evaluate(test: dict) -> dict:
    """Run one test question and return one row of the CSV file."""
    # Blank columns stay "" and are filled in by hand later.
    row = dict.fromkeys(COLUMNS, "")
    row["question"] = test["question"]
    row["expected_answer"] = test["expected_answer"]
    expected_page = test["expected_page"]
    row["expected_page"] = "none (trap)" if expected_page is None else expected_page

    try:
        pdf_bytes = (PROJECT_DIR / test["lecture_file"]).read_bytes()
        pages, _ = pdf_loader.load_pages(pdf_bytes)
        # This is fast after the first time, because the lecture is stored.
        collection = indexer.index_lecture(pages)
        result = qa.answer_question(collection, test["question"], explain_arabic=True)
    except (OSError, pdf_loader.PDFError, LLMError) as error:
        # Record the problem and continue. An error is not a wrong answer, so
        # page_correct stays empty.
        row["model_answer"] = f"ERROR: {error}"
        return row

    row["model_answer"] = result["answer"]
    if result["arabic_explanation"]:
        row["model_answer"] += "\n\n" + result["arabic_explanation"]
    row["cited_pages"] = ", ".join(str(page) for page in result["pages"])
    row["page_correct"] = is_page_correct(expected_page, result["pages"])
    return row


def main() -> None:
    tests = json.loads((EVAL_DIR / "test_set.json").read_text(encoding="utf-8"))
    rows = []
    for number, test in enumerate(tests, start=1):
        print(f"Question {number} of {len(tests)}...")
        rows.append(evaluate(test))

    # "utf-8-sig" makes Excel show the Arabic text correctly.
    output = EVAL_DIR / "results.csv"
    with output.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    checked = [row for row in rows if row["page_correct"] != ""]
    correct = sum(row["page_correct"] for row in checked)
    print(f"Page correct: {correct} of {len(checked)} answered questions.")
    if len(checked) < len(rows):
        print(f"{len(rows) - len(checked)} question(s) failed. See model_answer.")
    print(f"Saved {output}. Now fill in the empty columns by hand.")


if __name__ == "__main__":
    main()
