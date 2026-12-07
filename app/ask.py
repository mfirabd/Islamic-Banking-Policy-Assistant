"""Answer a question with citations. Run: python -m app.ask "your question" """

import sys

from app.answer import Answerer
from app.store import IndexMissingError


def main() -> None:
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        raise SystemExit('Usage: python -m app.ask "your question"')

    try:
        answer = Answerer().ask(question)
    except IndexMissingError as error:
        raise SystemExit(str(error))
    print(f"\n{answer.text}")
    if answer.citations:
        print("\nSources:")
        for c in answer.citations:
            print(f"  [{c.number}] {c.source}, page {c.page}")


if __name__ == "__main__":
    main()
