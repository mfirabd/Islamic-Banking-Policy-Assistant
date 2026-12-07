"""Search the index. Run: python -m app.search "your question" """

import sys

from app.embeddings import Embedder
from app.store import IndexMissingError, VectorStore


def main() -> None:
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        raise SystemExit('Usage: python -m app.search "your question"')

    vector = Embedder().embed_question(question)
    try:
        matches = VectorStore().search(vector)
    except IndexMissingError as error:
        raise SystemExit(str(error))
    for rank, match in enumerate(matches, start=1):
        print(f"\n[{rank}] {match.source}, page {match.page} (similarity {match.similarity:.2f})")
        print(match.text)


if __name__ == "__main__":
    main()
