# Islamic Banking Policy Assistant

A retrieval-augmented generation (RAG) project that will answer questions about public Bank Negara Malaysia (BNM) policy documents and cite the source page.

**Status: stage 1 of 5.** Search works. It does not generate answers yet.

| Stage | Goal | Status |
|---|---|---|
| 1 | Load PDFs and search them by meaning | Current |
| 2 | Answer with Gemini, cite pages, refuse when the documents don't cover it | Planned |
| 3 | FastAPI endpoint and simple web page | Planned |
| 4 | 20-question evaluation with measured accuracy | Planned |
| 5 | Docker and demo video | Planned |

## How stage 1 works

    Indexing:  PDF -> pages -> chunks -> vectors -> Chroma
    Search:    question -> vector -> closest chunks, with file and page

| File | Job |
|---|---|
| `app/config.py` | Settings |
| `app/chunking.py` | Reads PDFs and splits pages into overlapping chunks |
| `app/embeddings.py` | Turns text into vectors with Gemini |
| `app/store.py` | Saves and searches vectors in Chroma |
| `app/ingest.py` | Builds the index |
| `app/search.py` | Searches from the terminal |

## Setup (macOS)

Use Python 3.12 or 3.13.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

Add your Gemini API key to `.env`, then download these PDFs into `data/pdfs/`:

- [Shariah Governance (2019)](https://www.bnm.gov.my/media/knopsd2a/shariah-governance-policy-document-2019.pdf)
- [Hajah and Darurah (2024)](https://www.bnm.gov.my/media/45hmpqrv/pd-hajah-darurah-jan2024.pdf)
- [Hajah and Darurah FAQ (2024)](https://www.bnm.gov.my/media/odnbjptq/faq-hajah-darurah-jan2024.pdf)

The PDFs belong to BNM and are not included in this repository.

## Run

    pytest
    python -m app.ingest
    python -m app.search "How often must the Shariah committee meet?"

Run `python -m app.ingest` again after changing the PDFs or chunk settings.

## Known limits

- Scanned PDFs are not supported because there is no OCR.
- A paragraph that continues onto the next page is split between chunks.
- This is a learning project, not legal, regulatory or Shariah advice.
