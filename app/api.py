"""Web API and page. Run: uvicorn app.api:app --reload"""

from contextlib import asynccontextmanager
from pathlib import Path

import httpx2  # the HTTP client the Gemini SDK uses
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from google.genai import errors
from pydantic import BaseModel, Field

from app.answer import Answerer
from app.gemini import is_daily_quota
from app.store import IndexMissingError

PAGE = Path(__file__).parent / "static" / "index.html"


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class CitationOut(BaseModel):
    number: int
    source: str
    page: int


class AnswerOut(BaseModel):
    answer: str
    refused: bool
    citations: list[CitationOut]


def create_app(answerer: Answerer | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Build the real answerer at startup, so a missing API key stops the
        # server at once instead of failing on the first question.
        app.state.answerer = answerer or Answerer()
        yield

    app = FastAPI(title="Islamic Banking Policy Assistant", lifespan=lifespan)

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    # A plain `def`, not `async def`: Gemini and Chroma calls block, so FastAPI
    # runs this in a worker thread and other requests are not held up.
    @app.post("/ask", response_model=AnswerOut)
    def ask(body: Question) -> AnswerOut:
        question = body.question.strip()
        if len(question) < 3:
            raise HTTPException(422, "Please type a question.")
        try:
            result = app.state.answerer.ask(question)
        except IndexMissingError:
            raise HTTPException(503, "The document index has not been built yet.")
        except errors.APIError as error:
            if is_daily_quota(error):
                raise HTTPException(429, "Today's Gemini quota is used up. Please try again tomorrow.")
            raise HTTPException(503, "Gemini is not available right now. Please try again.")
        except httpx2.TimeoutException:
            raise HTTPException(503, "Gemini took too long to answer. Please try again.")
        return AnswerOut(
            answer=result.text,
            refused=result.refused,
            citations=[
                CitationOut(number=c.number, source=c.source, page=c.page)
                for c in result.citations
            ],
        )

    return app


app = create_app()
