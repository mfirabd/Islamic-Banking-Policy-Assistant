import pytest
from google.genai import errors

from app import gemini

DAILY = {"error": {"code": 429, "message": "quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"}}
MINUTE = {"error": {"code": 429, "message": "quotaId: GenerateRequestsPerMinutePerProjectPerModel"}}


def test_daily_quota_is_recognised():
    assert gemini.is_daily_quota(errors.ClientError(429, DAILY))
    assert not gemini.is_daily_quota(errors.ClientError(429, MINUTE))
    assert not gemini.is_daily_quota(errors.ServerError(503, {"error": {"message": "PerDay"}}))


def test_daily_quota_is_not_retried(monkeypatch):
    monkeypatch.setattr(gemini.time, "sleep", lambda s: pytest.fail("should not wait"))
    calls = []

    def call():
        calls.append(1)
        raise errors.ClientError(429, DAILY)

    with pytest.raises(errors.ClientError):
        gemini.with_retries(call)
    assert len(calls) == 1


def test_per_minute_limit_is_retried(monkeypatch):
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)
    calls = []

    def call():
        calls.append(1)
        if len(calls) < 3:
            raise errors.ClientError(429, MINUTE)
        return "ok"

    assert gemini.with_retries(call) == "ok"
    assert len(calls) == 3
