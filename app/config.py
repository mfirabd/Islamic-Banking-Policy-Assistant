"""All settings in one place."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

PDF_DIR = ROOT / "data" / "pdfs"
CHROMA_DIR = ROOT / "data" / "chroma"
COLLECTION = "bnm_policies"

EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_SIZE = 768

CHUNK_SIZE = 1200    # characters, roughly 200 words
CHUNK_OVERLAP = 200  # characters repeated between neighbouring chunks

GENERATION_MODEL = "gemini-3.5-flash"
TOP_K = 4  # chunks sent to Gemini with each question

# Chunks less similar than this are never sent to Gemini. Measured on the
# stage 1 index: questions the PDFs answer scored 0.73-0.79, unrelated ones
# (recipes, football, bank loan rates) 0.51-0.58. Banking questions the PDFs
# don't cover land in between (~0.68), so Gemini still has to refuse those.
MIN_SIMILARITY = 0.62


def get_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")
    return key
