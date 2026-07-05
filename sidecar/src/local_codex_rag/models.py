from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

type AnswerBackend = Literal["codex_cli", "openai_api"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True)


class HealthResponse(FrozenModel):
    ok: bool
    service: str


class IndexDocumentsRequest(FrozenModel):
    paths: tuple[Path, ...] = Field(min_length=1)
    collection: str = Field(default="local_docs", min_length=1)


class IndexDocumentsResponse(FrozenModel):
    indexed_files: int
    indexed_chunks: int
    collection: str


class QueryRequest(FrozenModel):
    question: str = Field(min_length=1)
    collection: str = Field(default="local_docs", min_length=1)
    top_k: int = Field(default=4, ge=1, le=12)


class SourceChunk(FrozenModel):
    path: str
    chunk_id: str
    text: str


class WorkflowNodeRunResponse(FrozenModel):
    node_id: str
    label: str
    duration_ms: float
    status: Literal["completed"]


class QueryResponse(FrozenModel):
    answer: str
    sources: tuple[SourceChunk, ...]
    log_summary: str
    node_runs: tuple[WorkflowNodeRunResponse, ...]
    trace_url: str | None


class WorkflowGraphNodeResponse(FrozenModel):
    node_id: str
    label: str
    description: str


class WorkflowGraphEdgeResponse(FrozenModel):
    source: str
    target: str


class WorkflowGraphResponse(FrozenModel):
    nodes: tuple[WorkflowGraphNodeResponse, ...]
    edges: tuple[WorkflowGraphEdgeResponse, ...]
    mermaid: str


class SettingsValidationRequest(FrozenModel):
    codex_command: str = Field(min_length=1)
    chroma_path: Path


class RuntimeSettingsRequest(FrozenModel):
    answer_backend: AnswerBackend = "codex_cli"
    codex_command: str = Field(min_length=1)
    timeout_seconds: int = Field(ge=10, le=600)
    chroma_path: Path
    embedding_model: str = Field(min_length=1)
    openai_model: str = Field(min_length=1)
    openai_api_key_env: str = Field(min_length=1)
    langsmith_tracing: bool = True
    langsmith_project: str = Field(default="local-codex-rag-desktop", min_length=1)
    langsmith_api_key_env: str = Field(default="LANGSMITH_API_KEY", min_length=1)
    langsmith_endpoint: str = Field(default="https://api.smith.langchain.com", min_length=1)


class SettingsValidationResponse(FrozenModel):
    ok: bool
    detail: str
