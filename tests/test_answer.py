"""Answer logic, tested with fakes so no API key or network is needed."""

from types import SimpleNamespace

from app import config
from app.answer import REFUSAL, Answerer, Reply
from app.store import Match


class FakeEmbedder:
    def embed_question(self, question):
        return [1.0, 0.0]


class FakeStore:
    def __init__(self, matches):
        self.matches = matches

    def search(self, vector, top_k=4):
        return self.matches[:top_k]


class FakeModels:
    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(parsed=self.reply, text=self.reply.model_dump_json())


def make(matches, reply):
    models = FakeModels(reply)
    client = SimpleNamespace(models=models)
    return Answerer(client=client, embedder=FakeEmbedder(), store=FakeStore(matches)), models


CLOSE = config.MIN_SIMILARITY + 0.1
FAR = config.MIN_SIMILARITY - 0.1
MATCHES = [
    Match(text="Meet every two months.", source="sg.pdf", page=11, similarity=CLOSE),
    Match(text="Members attend 75%.", source="sg.pdf", page=12, similarity=CLOSE),
]


def test_answer_cites_the_right_file_and_page():
    answerer, _ = make(MATCHES, Reply(covered=True, answer="Every two months [1].", citations=[1]))
    answer = answerer.ask("How often?")
    assert not answer.refused
    assert answer.text == "Every two months [1]."
    assert [(c.number, c.source, c.page) for c in answer.citations] == [(1, "sg.pdf", 11)]


def test_sources_and_pages_are_sent_to_gemini():
    answerer, models = make(MATCHES, Reply(covered=True, answer="x [1]", citations=[1]))
    answerer.ask("How often?")
    message = models.calls[0]["contents"]
    assert "[1] sg.pdf, page 11\nMeet every two months." in message
    assert "[2] sg.pdf, page 12" in message
    assert "Question: How often?" in message


def test_refuses_without_calling_gemini_when_nothing_is_close():
    far = [Match(text="x", source="a.pdf", page=1, similarity=FAR)]
    answerer, models = make(far, Reply(covered=True, answer="x [1]", citations=[1]))
    answer = answerer.ask("Nasi lemak recipe?")
    assert answer.refused and answer.text == REFUSAL
    assert models.calls == []


def test_only_close_chunks_are_sent():
    mixed = MATCHES[:1] + [Match(text="unrelated", source="b.pdf", page=2, similarity=FAR)]
    answerer, models = make(mixed, Reply(covered=True, answer="x [1]", citations=[1]))
    answerer.ask("How often?")
    assert "unrelated" not in models.calls[0]["contents"]


def test_refuses_when_gemini_says_not_covered():
    answerer, _ = make(MATCHES, Reply(covered=False, answer="", citations=[]))
    assert answerer.ask("Capital ratio?").refused


def test_refuses_when_answer_has_no_valid_citation():
    answerer, _ = make(MATCHES, Reply(covered=True, answer="Made up [7].", citations=[7]))
    assert answerer.ask("How often?").refused


def test_invalid_citations_are_dropped():
    answerer, _ = make(MATCHES, Reply(covered=True, answer="x [2]", citations=[2, 9, 2]))
    answer = answerer.ask("How often?")
    assert [(c.number, c.page) for c in answer.citations] == [(2, 12)]
