"""Shared Gemini helpers."""

import time
from typing import Callable, TypeVar

from google import genai
from google.genai import errors, types

from app import config

T = TypeVar("T")
MAX_ATTEMPTS = 5


def make_client() -> genai.Client:
    return genai.Client(
        api_key=config.get_api_key(),
        http_options=types.HttpOptions(timeout=config.GEMINI_TIMEOUT_SECONDS * 1000),
    )


def is_daily_quota(error: errors.APIError) -> bool:
    """True for the free tier's requests-per-day limit, as opposed to per-minute limits."""
    return error.code == 429 and "PerDay" in str(error)


def with_retries(call: Callable[[], T]) -> T:
    """Run a Gemini call, waiting and retrying on rate limits and server errors."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return call()
        except errors.APIError as error:
            if is_daily_quota(error):
                raise  # waiting seconds won't help; the quota resets the next day
            # 429 = rate limit, 5xx = temporary server problem. Others are real errors.
            retryable = error.code == 429 or error.code >= 500
            if not retryable or attempt == MAX_ATTEMPTS:
                raise
            wait = 15 * attempt
            print(f"  Gemini returned {error.code}, waiting {wait}s...")
            time.sleep(wait)
    raise AssertionError("unreachable")
