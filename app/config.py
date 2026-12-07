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

# Each model has its own free-tier quota, so GEMINI_MODEL can switch when one runs out.
# gemini-3.5-flash-lite scored 20/20 in eval/report.md and answers in a few seconds.
GENERATION_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.5-flash-lite"
TOP_K = 4  # chunks sent to Gemini with each question

# Some models sometimes queue requests for many minutes. Give up instead of hanging.
GEMINI_TIMEOUT_SECONDS = 60

# Chunks less similar than this are never sent to Gemini. In the stage 4
# evaluation, answerable questions scored 0.79-0.87 and unrelated ones 0.51-0.54.
# Banking questions the PDFs don't cover scored 0.64-0.69, above the cut-off, so
# Gemini refuses those itself. Kept low on purpose: a wrong refusal costs more
# than one extra Gemini call.
MIN_SIMILARITY = 0.62


def get_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")
    return key
