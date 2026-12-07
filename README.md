# Islamic Banking Policy Assistant

A retrieval-augmented generation (RAG) project that answers questions about public Bank Negara Malaysia (BNM) policy documents and cites the source page.

**Status: stage 3 of 5.** It answers questions in a web page or from the terminal, cites file and page, and refuses when the documents don't cover the question.

| Stage | Goal | Status |
|---|---|---|
| 1 | Load PDFs and search them by meaning | Done |
| 2 | Answer with Gemini, cite pages, refuse when the documents don't cover it | Done |
| 3 | FastAPI endpoint and simple web page | Current |
| 4 | 20-question evaluation with measured accuracy | Planned |
| 5 | Docker and demo video | Planned |

## How it works

    Indexing:  PDF -> pages -> chunks -> vectors -> Chroma
    Search:    question -> vector -> closest chunks, with file and page
    Answer:    closest chunks -> Gemini -> answer with [n] citations -> file and page

Refusing happens in two layers:

1. Chunks less similar than `MIN_SIMILARITY` (0.62) are dropped. If none are left, the
   answer is a refusal and Gemini is not called. Questions the PDFs answer scored
   0.73-0.79; unrelated questions scored 0.51-0.58.
2. Gemini must answer only from the numbered chunks and report when they don't cover the
   question. Banking questions the PDFs don't cover score around 0.68, so this layer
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
| `app/api.py` | FastAPI app: the web page and the `/ask` endpoint |
| `app/static/index.html` | The web page |

## Setup

Use Python 3.12 or 3.13.

macOS:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

Windows (PowerShell):

    py -3.13 -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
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

## Known limits

- Scanned PDFs are not supported because there is no OCR.
- A paragraph that continues onto the next page is split between chunks.
- Gemini sometimes leaves out the inline [n] markers even though it lists the sources.
- The 0.62 cut-off was set from a handful of questions. Stage 4 will measure it properly.
- The API has no login or rate limit. Run it on your own machine only; every question uses your Gemini quota.
- This is a learning project, not legal, regulatory or Shariah advice.
