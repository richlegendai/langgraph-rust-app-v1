from dataclasses import dataclass
from pathlib import Path

from local_codex_rag.documents import load_chunks
from local_codex_rag.embeddings import (
    HashingEmbeddingProvider,
    SentenceTransformerEmbeddingProvider,
)
from local_codex_rag.langsmith_tracing import configure_langsmith
from local_codex_rag.models import (
    IndexDocumentsResponse,
    QueryResponse,
    SourceChunk,
    WorkflowNodeRunResponse,
)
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
        trace_state = configure_langsmith(self.settings)
        state = run_rag_workflow(
            store=self.store,
            config=RagWorkflowConfig(
                codex_command=self.settings.codex_command,
                answer_backend=self.settings.answer_backend,
                openai_model=self.settings.openai_model,
                openai_api_key_env=self.settings.openai_api_key_env,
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
            log_summary=(
                f"{len(sources)} chunks used, workflow {self.settings.workflow_backend}, "
                f"{trace_state.detail}, "
                f"timeout {self.settings.timeout_seconds}s"
            ),
            node_runs=tuple(
                WorkflowNodeRunResponse(
                    node_id=node.node_id,
                    label=node.label,
                    duration_ms=node.duration_ms,
                    status="completed",
                )
                for node in state["node_runs"]
            ),
            trace_url=trace_state.trace_url,
        )


def create_service(settings: AppSettings) -> RagService:
    if settings.vector_backend == "memory":
        return RagService(settings=settings, store=InMemoryVectorStore(HashingEmbeddingProvider()))

    embedding_provider = SentenceTransformerEmbeddingProvider(settings.embedding_model)
    store = ChromaVectorStore(path=settings.chroma_path, embedding_provider=embedding_provider)
    return RagService(settings=settings, store=store)
