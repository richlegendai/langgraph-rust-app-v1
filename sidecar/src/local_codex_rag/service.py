from dataclasses import dataclass
from pathlib import Path

from local_codex_rag.documents import load_chunks
from local_codex_rag.embeddings import (
    HashingEmbeddingProvider,
    SentenceTransformerEmbeddingProvider,
)
from local_codex_rag.models import IndexDocumentsResponse, QueryResponse, SourceChunk
from local_codex_rag.settings import AppSettings
from local_codex_rag.vector_store import ChromaVectorStore, InMemoryVectorStore, VectorStore
from local_codex_rag.workflow import RagWorkflowConfig, run_rag_workflow


@dataclass(slots=True)
class RagService:
    settings: AppSettings
    store: VectorStore

    def index_documents(
        self,
        paths: tuple[Path, ...],
        collection: str,
    ) -> IndexDocumentsResponse:
        chunks = load_chunks(paths)
        indexed_chunks = self.store.index(collection=collection, chunks=chunks)
        return IndexDocumentsResponse(
            indexed_files=len(paths),
            indexed_chunks=indexed_chunks,
            collection=collection,
        )

    def query(self, question: str, collection: str, top_k: int) -> QueryResponse:
        state = run_rag_workflow(
            store=self.store,
            config=RagWorkflowConfig(
                codex_command=self.settings.codex_command,
                timeout_seconds=self.settings.timeout_seconds,
                max_context_chars=self.settings.max_context_chars,
                backend=self.settings.workflow_backend,
            ),
            question=question,
            collection=collection,
            top_k=top_k,
        )
        sources = tuple(
            SourceChunk(path=chunk.path, chunk_id=chunk.chunk_id, text=chunk.text)
            for chunk in state["retrieved_chunks"]
        )
        return QueryResponse(
            answer=state["answer"],
            sources=sources,
            log_summary=f"{len(sources)} chunks used, timeout {self.settings.timeout_seconds}s",
        )


def create_service(settings: AppSettings) -> RagService:
    if settings.vector_backend == "memory":
        return RagService(settings=settings, store=InMemoryVectorStore(HashingEmbeddingProvider()))

    embedding_provider = SentenceTransformerEmbeddingProvider(settings.embedding_model)
    store = ChromaVectorStore(path=settings.chroma_path, embedding_provider=embedding_provider)
    return RagService(settings=settings, store=store)
