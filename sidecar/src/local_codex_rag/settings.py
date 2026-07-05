from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

type VectorBackend = Literal["chroma", "memory"]
type WorkflowBackend = Literal["langgraph", "sequential"]


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOCAL_CODEX_RAG_", env_file=".env")

    service_name: str = "local-codex-rag-sidecar"
    vector_backend: VectorBackend = "chroma"
    workflow_backend: WorkflowBackend = "langgraph"
    chroma_path: Path = Path("data/chroma_db")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    codex_command: str = "codex exec --skip-git-repo-check -"
    timeout_seconds: int = Field(default=120, ge=10, le=600)
    max_context_chars: int = Field(default=12_000, ge=1_000, le=80_000)


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
