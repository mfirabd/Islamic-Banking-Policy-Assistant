"""Build the search index. Run: python -m app.ingest"""

from app import config
from app.chunking import load_pdf
from app.embeddings import Embedder
from app.store import VectorStore


def main() -> None:
    paths = sorted(config.PDF_DIR.glob("*.pdf"))
    if not paths:
        raise SystemExit(f"No PDFs found in {config.PDF_DIR}")

    chunks = []
    for path in paths:
        found = load_pdf(path, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        print(f"{path.name}: {len(found)} chunks")
        if not found:
            print("  Warning: no text found. This may be a scanned PDF.")
        chunks.extend(found)
    if not chunks:
        raise SystemExit("None of the PDFs contain readable text.")

    vectors = Embedder().embed_documents([c.text for c in chunks])
    VectorStore().rebuild(chunks, vectors)
    print(f"Done. Indexed {len(chunks)} chunks from {len(paths)} PDFs.")


if __name__ == "__main__":
    main()
