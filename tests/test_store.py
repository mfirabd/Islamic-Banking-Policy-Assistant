from app.chunking import Chunk
from app.store import VectorStore


def make_chunk(name: str, page: int) -> Chunk:
    return Chunk(id=name, text=f"about {name}", source=f"{name}.pdf", page=page)


def test_search_returns_closest_chunk_with_its_page(tmp_path):
    store = VectorStore(tmp_path)
    store.rebuild([make_chunk("a", 3), make_chunk("b", 7)], [[1.0, 0.0], [0.0, 1.0]])
    best = store.search([0.1, 0.9], top_k=1)[0]
    assert (best.source, best.page) == ("b.pdf", 7)


def test_rebuild_removes_old_chunks(tmp_path):
    store = VectorStore(tmp_path)
    store.rebuild([make_chunk("old", 1)], [[1.0, 0.0]])
    store.rebuild([make_chunk("new", 1)], [[1.0, 0.0]])
    assert [m.source for m in store.search([1.0, 0.0])] == ["new.pdf"]
