from dataclasses import dataclass
from os import environ

from local_codex_rag.settings import AppSettings


@dataclass(frozen=True, slots=True)
class LangSmithTraceState:
    enabled: bool
    detail: str


def configure_langsmith(settings: AppSettings) -> LangSmithTraceState:
    if not settings.langsmith_tracing:
        environ["LANGSMITH_TRACING"] = "false"
        return LangSmithTraceState(enabled=False, detail="langsmith disabled")

    api_key = environ.get(settings.langsmith_api_key_env, "").strip()
    if api_key == "":
        environ["LANGSMITH_TRACING"] = "false"
        return LangSmithTraceState(
            enabled=False,
            detail=f"langsmith disabled missing {settings.langsmith_api_key_env}",
        )

    environ["LANGSMITH_TRACING"] = "true"
    environ["LANGSMITH_API_KEY"] = api_key
    environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    return LangSmithTraceState(
        enabled=True,
        detail=f"langsmith project {settings.langsmith_project}",
    )
