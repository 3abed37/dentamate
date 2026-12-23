"""All settings of DentaMate live here, so they are easy to find and change."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Folder that contains this file (the project root).
PROJECT_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Gemini models
# ---------------------------------------------------------------------------
# Google renames and retires models often. If you see a "model not found"
# error, pick a current name from https://ai.google.dev/gemini-api/docs/models
# and either change it here or set the variable in your .env file.
load_dotenv(PROJECT_DIR / ".env")
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")
# Used when the first model is busy or its limit is reached. We chose the "lite"
# models because in our test (December 2026, free key) they answered in about
# 2 seconds, while the bigger Flash models were overloaded and timed out.
BACKUP_CHAT_MODEL = os.getenv("GEMINI_BACKUP_CHAT_MODEL", "gemini-3.1-flash-lite")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2")

# How many numbers each embedding vector has. Google recommends 768, 1536 or
# 3072. 768 is the smallest of these, so it is the fastest to store and search.
EMBEDDING_SIZE = 768

# How many chunks we send to the embedding model in one request.
EMBEDDING_BATCH_SIZE = 50

# How many times we try a Gemini request before giving up, how many seconds we
# wait after each failed try, and how long one try may take.
MAX_ATTEMPTS = 4
RETRY_WAITS = [1, 5, 15]
REQUEST_TIMEOUT = 40

# ---------------------------------------------------------------------------
# PDF limits and chunking
# ---------------------------------------------------------------------------
MAX_PAGES = 300          # Bigger PDFs are refused with a clear message.
CHUNK_SIZE = 900         # Maximum characters in one chunk.
CHUNK_OVERLAP = 150      # Characters repeated between neighbouring chunks.

# ---------------------------------------------------------------------------
# Question answering
# ---------------------------------------------------------------------------
TOP_K = 6                # How many chunks we retrieve for each question.

# Cosine distance: 0 = same meaning, 1 = unrelated. Chunks further away than
# this are thrown away. On the sample lecture, good questions were at 0.24-0.39
# and an unrelated question (football) was at 0.53. A question on the same topic
# but not in the lecture can still be close (0.33), so the strict prompt in
# src/qa.py remains the main protection. Check this value with real lectures.
MAX_DISTANCE = 0.5

# Quiz and checklist read the lecture itself, up to this many characters.
MAX_LECTURE_CHARS = 300_000

# ---------------------------------------------------------------------------
# Storage and quiz settings
# ---------------------------------------------------------------------------
CHROMA_DIR = PROJECT_DIR / "chroma_db"
SAMPLE_PDF = PROJECT_DIR / "sample_data" / "sample_lecture.pdf"
MIN_QUESTIONS = 3
MAX_QUESTIONS = 10
GOOD_SCORE = 0.7         # 70% or more shows the small celebration.

# AI requests allowed in one hour (see src/limits.py). An upload, a question, a
# quiz and a checklist each count as one.
VISITOR_LIMIT = 40
SITE_LIMIT = 200

DISCLAIMER = (
    "Study aid only. Not a substitute for your instructor or clinical judgment."
)


def get_api_key() -> str:
    """Return the Gemini key from the environment or .env ("" if missing).

    Streamlit Community Cloud puts the "Secrets" of the app in the
    environment, so the same code works on the public website.
    """
    # Reading .env again lets a student add the key without restarting the app.
    load_dotenv(PROJECT_DIR / ".env")
    return os.getenv("GEMINI_API_KEY", "").strip()
