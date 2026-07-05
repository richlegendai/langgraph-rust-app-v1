from functools import lru_cache
from pathlib import Path
from typing import Final, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

type VectorBackend = Literal["chroma", "memory"]
type WorkflowBackend = Literal["langgraph", "sequential"]
type AnswerBackend = Literal["codex_cli", "openai_api"]

DEFAULT_CODEX_COMMAND: Final = (
    "codex exec --skip-git-repo-check --ignore-rules --ignore-user-config "
    "--ephemeral --sandbox read-only --cd /tmp -"
)


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOCAL_CODEX_RAG_", env_file=".env")

    service_name: str = "local-codex-rag-sidecar"
    vector_backend: VectorBackend = "chroma"
    workflow_backend: WorkflowBackend = "langgraph"
    answer_backend: AnswerBackend = "codex_cli"
    chroma_path: Path = Path("data/chroma_db")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    codex_command: str = DEFAULT_CODEX_COMMAND
    openai_model: str = "gpt-5.5"
    openai_api_key_env: str = "OPENAI_API_KEY"
    langsmith_tracing: bool = True
    langsmith_project: str = "local-codex-rag-desktop"
    langsmith_api_key_env: str = "LANGSMITH_API_KEY"
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    timeout_seconds: int = Field(default=120, ge=10, le=600)
    max_context_chars: int = Field(default=12_000, ge=1_000, le=80_000)


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
