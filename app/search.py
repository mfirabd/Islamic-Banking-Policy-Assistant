"""Search the index. Run: python -m app.search "your question" """

import sys

from app.embeddings import Embedder
from app.store import VectorStore


def main() -> None:
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        raise SystemExit('Usage: python -m app.search "your question"')

    vector = Embedder().embed_question(question)
    for rank, match in enumerate(VectorStore().search(vector), start=1):
        print(f"\n[{rank}] {match.source}, page {match.page} (similarity {match.similarity:.2f})")
        print(match.text)


if __name__ == "__main__":
    main()
