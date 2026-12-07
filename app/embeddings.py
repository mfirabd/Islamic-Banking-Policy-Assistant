"""Step 2: turn text into vectors, so similar meanings end up close together."""

from google import genai
from google.genai import types

from app import config
from app.gemini import make_client, with_retries

BATCH_SIZE = 20


class Embedder:
    def __init__(self, client: genai.Client | None = None):
        self.client = client or make_client()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for i in range(0, len(texts), BATCH_SIZE):
            batch = [f"title: none | text: {t}" for t in texts[i : i + BATCH_SIZE]]
            vectors.extend(self._embed(batch))
            print(f"  embedded {len(vectors)} of {len(texts)} chunks")
        return vectors

    def embed_question(self, question: str) -> list[float]:
        # Questions and documents use different prefixes. The model is trained
        # to match a short question with a longer passage that answers it.
        return self._embed([f"task: question answering | query: {question}"])[0]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        # Each text needs its own Content object. This model merges a plain
        # list of strings into ONE vector, which would silently break search.
        contents = [types.Content(parts=[types.Part(text=t)]) for t in texts]

        result = with_retries(
            lambda: self.client.models.embed_content(
                model=config.EMBEDDING_MODEL,
                contents=contents,
                config=types.EmbedContentConfig(output_dimensionality=config.EMBEDDING_SIZE),
            )
        )
        vectors = [e.values for e in result.embeddings]
        if len(vectors) != len(texts):
            raise RuntimeError(f"Sent {len(texts)} texts but received {len(vectors)} vectors")
        return vectors
