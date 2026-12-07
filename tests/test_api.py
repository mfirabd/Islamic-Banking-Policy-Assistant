"""API tests with a fake answerer, so no API key or network is needed."""

import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from app.answer import REFUSAL, Answer, Citation
from app.api import create_app
from app.store import IndexMissingError


class FakeAnswerer:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.questions = answer, error, []

    def ask(self, question):
        self.questions.append(question)
        if self.error:
            raise self.error
        return self.answer


ANSWER = Answer(
    text="Every two months [1].",
    citations=[Citation(number=1, source="sg.pdf", page=11)],
    refused=False,
)


def client_for(answerer):
    return TestClient(create_app(answerer))


def test_ask_returns_answer_and_citations():
    answerer = FakeAnswerer(ANSWER)
    with client_for(answerer) as client:
        response = client.post("/ask", json={"question": "  How often?  "})
    assert response.status_code == 200
    assert response.json() == {
        "answer": "Every two months [1].",
        "refused": False,
        "citations": [{"number": 1, "source": "sg.pdf", "page": 11}],
    }
    assert answerer.questions == ["How often?"]


def test_refusal_is_a_normal_answer():
    refusal = Answer(text=REFUSAL, citations=[], refused=True)
    with client_for(FakeAnswerer(refusal)) as client:
        body = client.post("/ask", json={"question": "Nasi lemak?"}).json()
    assert body == {"answer": REFUSAL, "refused": True, "citations": []}


@pytest.mark.parametrize("question", ["", "  ", "   a  ", "x" * 501])
def test_rejects_empty_or_too_long_questions(question):
    answerer = FakeAnswerer(ANSWER)
    with client_for(answerer) as client:
        response = client.post("/ask", json={"question": question})
    assert response.status_code == 422
    assert answerer.questions == []


def test_missing_index_is_503():
    with client_for(FakeAnswerer(error=IndexMissingError("no index"))) as client:
        response = client.post("/ask", json={"question": "How often?"})
    assert response.status_code == 503
    assert "index" in response.json()["detail"]


def test_gemini_failure_is_503():
    error = errors.ServerError(503, {"error": {"message": "busy"}})
    with client_for(FakeAnswerer(error=error)) as client:
        response = client.post("/ask", json={"question": "How often?"})
    assert response.status_code == 503
    assert "Gemini" in response.json()["detail"]


def test_page_and_health():
    with client_for(FakeAnswerer(ANSWER)) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "text/html" in page.headers["content-type"]
        assert "Islamic Banking Policy Assistant" in page.text
        assert client.get("/health").json() == {"status": "ok"}


def test_daily_quota_is_429():
    error = errors.ClientError(429, {"error": {"message": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}})
    with client_for(FakeAnswerer(error=error)) as client:
        response = client.post("/ask", json={"question": "How often?"})
    assert response.status_code == 429
    assert "quota" in response.json()["detail"]


def test_gemini_timeout_is_503():
    import httpx2

    with client_for(FakeAnswerer(error=httpx2.ReadTimeout("slow"))) as client:
        response = client.post("/ask", json={"question": "How often?"})
    assert response.status_code == 503
    assert "too long" in response.json()["detail"]
