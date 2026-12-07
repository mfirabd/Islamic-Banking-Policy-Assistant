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


def get_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")
    return key
