# Islamic Banking Policy Assistant

A retrieval-augmented generation (RAG) project that answers questions about public Bank Negara Malaysia (BNM) policy documents and cites the source page.

**Status: all 5 stages done.** It answers questions in a web page or from the terminal, cites file and page, and refuses when the documents don't cover the question. On a 20-question evaluation it scored 20/20 (see [eval/report.md](eval/report.md)).

![The web page answering a question with a page citation](docs/screenshot.png)

[Watch the 43-second demo](docs/demo.webm): a covered question, a partly covered one, and one it refuses.

| Stage | Goal | Status |
|---|---|---|
| 1 | Load PDFs and search them by meaning | Done |
| 2 | Answer with Gemini, cite pages, refuse when the documents don't cover it | Done |
| 3 | FastAPI endpoint and simple web page | Done |
| 4 | 20-question evaluation with measured accuracy | Done |
| 5 | Docker and demo video | Done |

## How it works

    Indexing:  PDF -> pages -> chunks -> vectors -> Chroma
    Search:    question -> vector -> closest chunks, with file and page
    Answer:    closest chunks -> Gemini -> answer with [n] citations -> file and page

Refusing happens in two layers:

1. Chunks less similar than `MIN_SIMILARITY` (0.62) are dropped. If none are left, the
   answer is a refusal and Gemini is not called. In the evaluation, answerable questions
   scored 0.79-0.87 and unrelated questions 0.51-0.54.
2. Gemini must answer only from the numbered chunks and report when they don't cover the
   question. Banking questions the PDFs don't cover scored 0.64-0.69, so this layer
   catches them. An answer that cites no chunk it was given is also refused.

| File | Job |
|---|---|
| `app/config.py` | Settings |
| `app/chunking.py` | Reads PDFs and splits pages into overlapping chunks |
| `app/gemini.py` | Gemini client and retries on rate limits |
| `app/embeddings.py` | Turns text into vectors with Gemini |
| `app/store.py` | Saves and searches vectors in Chroma |
| `app/ingest.py` | Builds the index |
| `app/search.py` | Searches from the terminal |
| `app/answer.py` | Writes a cited answer, or refuses |
| `app/ask.py` | Asks questions from the terminal |
| `app/evaluate.py` | Runs the evaluation and writes the report |
| `eval/questions.json` | The 20 evaluation questions, expected pages and required facts |
| `scripts/record_demo.py` | Records the demo video |
| `Dockerfile`, `compose.yaml` | Container setup |
| `app/api.py` | FastAPI app: the web page and the `/ask` endpoint |
| `app/static/index.html` | The web page |

## Setup

Use Python 3.12 or 3.13.

macOS:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    cp .env.example .env

Windows (PowerShell):

    py -3.13 -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements-dev.txt
    copy .env.example .env

Add your Gemini API key to `.env`, then download these PDFs into `data/pdfs/`:

- [Shariah Governance (2019)](https://www.bnm.gov.my/media/knopsd2a/shariah-governance-policy-document-2019.pdf)
- [Hajah and Darurah (2024)](https://www.bnm.gov.my/media/45hmpqrv/pd-hajah-darurah-jan2024.pdf)
- [Hajah and Darurah FAQ (2024)](https://www.bnm.gov.my/media/odnbjptq/faq-hajah-darurah-jan2024.pdf)

The PDFs belong to BNM and are not included in this repository.

## Run

    pytest
    python -m app.ingest
    python -m app.search "How often must the Shariah committee meet?"
    python -m app.ask "How often must the Shariah committee meet?"

Example answer:

    At minimum, an IFI must hold its Shariah committee meetings at least once every two
    months, as stated in paragraph S 11.2. ...

    Sources:
      [1] shariah-governance-policy-document-2019.pdf, page 11

Run `python -m app.ingest` again after changing the PDFs or chunk settings.

### Web page and API

    uvicorn app.api:app --reload

Open http://localhost:8000 for the page, or http://localhost:8000/docs for the API reference.

    POST /ask   {"question": "How often must the Shariah committee meet?"}

    200 {"answer": "At minimum, an IFI must hold ... (S 11.2) ...",
         "refused": false,
         "citations": [{"number": 1, "source": "shariah-governance-policy-document-2019.pdf", "page": 11}]}

A refusal is a normal `200` with `"refused": true` and no citations. Questions must be 3 to
500 characters (`422` otherwise). If the index is missing or Gemini is down after retries,
the answer is `503`. `GET /health` returns `{"status": "ok"}`.

The server reads the API key at startup and stops at once if it is missing.

## Docker

Put the PDFs in `data/pdfs/` and your key in `.env` first. Then:

    docker compose build
    docker compose run --rm app python -m app.ingest
    docker compose up -d

Open http://localhost:8000. The PDFs are mounted read-only, and the index is kept in a
Docker volume named `chroma`, so it survives restarts and rebuilds. Run the ingest command
again after changing the PDFs. The port is bound to 127.0.0.1 because the API has no login.

The image is about 870 MB and runs as a non-root user. Tested with Docker Desktop 4.101 on
Windows: build, ingest, health check, answers and refusals, and the index surviving
`docker compose down` and `up`.

`requirements.txt` holds what the app needs to run, and the image installs only that.
`requirements-dev.txt` adds pytest, httpx and Playwright for development.

## Demo video

With the server running:

    playwright install ffmpeg
    python scripts/record_demo.py --channel msedge

This drives the page in a real browser and writes `docs/demo.webm`. Leave out `--channel`
to use Playwright's own Chromium (`playwright install chromium` first). It makes three
Gemini calls.

## Evaluation

    python -m app.evaluate

This asks the 20 questions in [eval/questions.json](eval/questions.json) and writes
[eval/report.md](eval/report.md) and `eval/results.json`. There are 14 questions the
documents answer and 6 they don't (four banking questions they don't cover, two unrelated).

- An answerable question passes when it is not refused, cites at least one expected page,
  and the answer contains every required fact (keyword match, case-insensitive).
- An uncovered question passes when it is refused.

Latest result with `gemini-3.5-flash-lite`:

| Measure | Result |
|---|---|
| Overall accuracy | 20/20 (100%) |
| Answerable questions answered correctly | 14/14 |
| Answerable questions citing an expected page | 14/14 |
| Answerable questions wrongly refused | 0/14 |
| Uncovered questions correctly refused | 6/6 (2 by the cut-off, 4 by Gemini) |

The free tier allows 20 answer requests per model per day, about one full run. If the
quota runs out partway, progress is saved and the next run continues where it stopped.
To use another model, set `GEMINI_MODEL` in `.env`.

## Known limits

- Scanned PDFs are not supported because there is no OCR.
- A paragraph that continues onto the next page is split between chunks.
- Gemini sometimes leaves out the inline [n] markers even though it lists the sources.
- 20 questions is a small test set, written by the same person who built the system. A perfect score shows the main paths work, not that every answer will be right.
- Keyword checks can't judge reasoning. In one answer Gemini merged two of the four hajah/darurah preconditions into one clause and still passed.
- The free tier allows 20 answers per model per day. Some models also queue requests for minutes at busy times, so each Gemini call gives up after 60 seconds (`503` from the API).
- The API has no login or rate limit. Run it on your own machine only; every question uses your Gemini quota.
- This is a learning project, not legal, regulatory or Shariah advice.
