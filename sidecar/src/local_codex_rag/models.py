from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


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


class QueryResponse(FrozenModel):
    answer: str
    sources: tuple[SourceChunk, ...]
    log_summary: str


class SettingsValidationRequest(FrozenModel):
    codex_command: str = Field(min_length=1)
    chroma_path: Path


class SettingsValidationResponse(FrozenModel):
    ok: bool
    detail: str
