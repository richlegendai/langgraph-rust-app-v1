from collections.abc import Sequence
from hashlib import blake2b
from typing import Protocol

from local_codex_rag.errors import DependencyUnavailableError


class EmbeddingProvider(Protocol):
    def embed(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]: ...


class HashingEmbeddingProvider:
    def __init__(self, dimensions: int = 64) -> None:
        self._dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        return tuple(self._embed_one(text) for text in texts)

    def _embed_one(self, text: str) -> tuple[float, ...]:
        vector = [0.0] * self._dimensions
        for token in text.lower().split():
            digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "big") % self._dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign

        norm = sum(value * value for value in vector) ** 0.5
        if norm == 0.0:
            return tuple(vector)
        return tuple(value / norm for value in vector)


class SentenceTransformerEmbeddingProvider:
    def __init__(self, model_name: str) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise DependencyUnavailableError(
                package="sentence-transformers",
                detail="install with `uv sync --extra rag`",
            ) from exc

        self._model = SentenceTransformer(model_name)

    def embed(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        encoded = self._model.encode(list(texts), normalize_embeddings=True)
        return tuple(tuple(float(value) for value in row) for row in encoded)
