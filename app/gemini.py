"""Shared Gemini helpers."""

import time
from typing import Callable, TypeVar

from google import genai
from google.genai import errors

from app import config

T = TypeVar("T")
MAX_ATTEMPTS = 5


def make_client() -> genai.Client:
    return genai.Client(api_key=config.get_api_key())


def with_retries(call: Callable[[], T]) -> T:
    """Run a Gemini call, waiting and retrying on rate limits and server errors."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return call()
        except errors.APIError as error:
            # 429 = rate limit, 5xx = temporary server problem. Others are real errors.
            retryable = error.code == 429 or error.code >= 500
            if not retryable or attempt == MAX_ATTEMPTS:
                raise
            wait = 15 * attempt
            print(f"  Gemini returned {error.code}, waiting {wait}s...")
            time.sleep(wait)
    raise AssertionError("unreachable")
