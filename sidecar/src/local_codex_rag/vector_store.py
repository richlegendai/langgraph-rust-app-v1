from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from typing import Protocol

from local_codex_rag.documents import DocumentChunk
from local_codex_rag.embeddings import EmbeddingProvider
from local_codex_rag.errors import DependencyUnavailableError


@dataclass(frozen=True, slots=True)
class SearchHit:
    chunk: DocumentChunk
    score: float


class VectorStore(Protocol):
    def index(self, collection: str, chunks: tuple[DocumentChunk, ...]) -> int: ...

    def search(self, collection: str, question: str, top_k: int) -> tuple[SearchHit, ...]: ...


class InMemoryVectorStore:
    def __init__(self, embedding_provider: EmbeddingProvider) -> None:
        self._embedding_provider = embedding_provider
        self._collections: dict[str, tuple[tuple[DocumentChunk, tuple[float, ...]], ...]] = {}

    def index(self, collection: str, chunks: tuple[DocumentChunk, ...]) -> int:
        embeddings = self._embedding_provider.embed(tuple(chunk.text for chunk in chunks))
        self._collections[collection] = tuple(zip(chunks, embeddings, strict=True))
        return len(chunks)

    def search(self, collection: str, question: str, top_k: int) -> tuple[SearchHit, ...]:
        query_embedding = self._embedding_provider.embed((question,))[0]
        rows = self._collections.get(collection, ())
        scored = tuple(
            SearchHit(chunk=chunk, score=_cosine_similarity(query_embedding, embedding))
            for chunk, embedding in rows
        )
        return tuple(sorted(scored, key=lambda hit: hit.score, reverse=True)[:top_k])


class ChromaVectorStore:
    def __init__(self, path: Path, embedding_provider: EmbeddingProvider) -> None:
        try:
            import chromadb
        except ImportError as exc:
            raise DependencyUnavailableError(
                package="chromadb",
                detail="install with `uv sync --extra rag`",
            ) from exc

        self._client = chromadb.PersistentClient(path=str(path))
        self._embedding_provider = embedding_provider

    def index(self, collection: str, chunks: tuple[DocumentChunk, ...]) -> int:
        collection_handle = self._client.get_or_create_collection(name=collection)
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [{"path": chunk.path, "chunk_id": chunk.chunk_id} for chunk in chunks]
        embeddings = [list(row) for row in self._embedding_provider.embed(tuple(documents))]

        if ids:
            collection_handle.upsert(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings,
            )

        return len(chunks)

    def search(self, collection: str, question: str, top_k: int) -> tuple[SearchHit, ...]:
        collection_handle = self._client.get_or_create_collection(name=collection)
        query_embedding = list(self._embedding_provider.embed((question,))[0])
        result = collection_handle.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        hits: list[SearchHit] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=True):
            path = str(metadata.get("path", "unknown"))
            chunk_id = str(metadata.get("chunk_id", path))
            hits.append(
                SearchHit(
                    chunk=DocumentChunk(path=path, chunk_id=chunk_id, text=str(document)),
                    score=1.0 - float(distance),
                )
            )
        return tuple(hits)


def _cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = sqrt(sum(value * value for value in left))
    right_norm = sqrt(sum(value * value for value in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return numerator / (left_norm * right_norm)
