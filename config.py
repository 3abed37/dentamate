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
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.8-flash")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2")

# How many numbers each embedding vector has. Google recommends 768, 1536 or
# 3072. 768 is the smallest of these, so it is the fastest to store and search.
EMBEDDING_SIZE = 768

# How many chunks we send to the embedding model in one request.
EMBEDDING_BATCH_SIZE = 50

# How many times we try a Gemini request before giving up, and how many
# seconds we wait after each failed try.
MAX_ATTEMPTS = 4
RETRY_WAITS = [2, 6, 15]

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
# this are thrown away. It is deliberately loose because Arabic questions about
# an English lecture have larger distances. The strict prompt in src/qa.py is
# the main protection against made-up answers. Tune this with eval/run_eval.py.
MAX_DISTANCE = 0.75

# Quiz and checklist read the lecture itself, up to this many characters.
MAX_LECTURE_CHARS = 300_000

# ---------------------------------------------------------------------------
# Storage and quiz settings
# ---------------------------------------------------------------------------
CHROMA_DIR = PROJECT_DIR / "chroma_db"
MIN_QUESTIONS = 3
MAX_QUESTIONS = 10
GOOD_SCORE = 0.7         # 70% or more shows the small celebration.

DISCLAIMER = (
    "Study aid only. Not a substitute for your instructor or clinical judgment."
)


def get_api_key() -> str:
    """Return the Gemini key from the environment or .env ("" if missing)."""
    # Reading .env again lets a student add the key without restarting the app.
    load_dotenv(PROJECT_DIR / ".env")
    return os.getenv("GEMINI_API_KEY", "").strip()
