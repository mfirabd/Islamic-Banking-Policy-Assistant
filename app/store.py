"""Step 3: save the vectors in Chroma and find the closest ones to a question."""

from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.errors import NotFoundError

from app import config
from app.chunking import Chunk


class IndexMissingError(RuntimeError):
    """The index has not been built yet."""


@dataclass
class Match:
    text: str
    source: str
    page: int
    similarity: float  # higher is closer


class VectorStore:
    def __init__(self, path: Path = config.CHROMA_DIR):
        self.client = chromadb.PersistentClient(
            path=str(path), settings=Settings(anonymized_telemetry=False)
        )

    def rebuild(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """Replace everything, so deleted or changed PDFs leave nothing behind."""
        try:
            self.client.delete_collection(config.COLLECTION)
        except NotFoundError:
            pass  # first run
        collection = self.client.create_collection(
            config.COLLECTION,
            embedding_function=None,  # we make the vectors ourselves
            configuration={"hnsw": {"space": "cosine"}},
        )
        collection.add(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=vectors,
            metadatas=[{"source": c.source, "page": c.page} for c in chunks],
        )

    def search(self, vector: list[float], top_k: int = 4) -> list[Match]:
        try:
            collection = self.client.get_collection(config.COLLECTION, embedding_function=None)
        except NotFoundError:
            raise IndexMissingError("No index yet. Run: python -m app.ingest") from None
        result = collection.query(query_embeddings=[vector], n_results=top_k)
        return [
            Match(text=text, source=meta["source"], page=meta["page"], similarity=1 - distance)
            for text, meta, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0]
            )
        ]
