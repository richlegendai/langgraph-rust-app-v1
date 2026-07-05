from dataclasses import dataclass
from os import environ
from urllib.parse import quote

from local_codex_rag.settings import AppSettings


@dataclass(frozen=True, slots=True)
class LangSmithTraceState:
    enabled: bool
    detail: str
    trace_url: str | None


def configure_langsmith(settings: AppSettings) -> LangSmithTraceState:
    if not settings.langsmith_tracing:
        environ["LANGSMITH_TRACING"] = "false"
        return LangSmithTraceState(enabled=False, detail="langsmith disabled", trace_url=None)

    api_key = environ.get(settings.langsmith_api_key_env, "").strip()
    if api_key == "":
        environ["LANGSMITH_TRACING"] = "false"
        return LangSmithTraceState(
            enabled=False,
            detail=f"langsmith disabled missing {settings.langsmith_api_key_env}",
            trace_url=None,
        )

    environ["LANGSMITH_TRACING"] = "true"
    environ["LANGSMITH_API_KEY"] = api_key
    environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    return LangSmithTraceState(
        enabled=True,
        detail=f"langsmith project {settings.langsmith_project}",
        trace_url=build_langsmith_project_url(settings),
    )


def build_langsmith_project_url(settings: AppSettings) -> str:
    host = "https://eu.smith.langchain.com"
    if "eu.api.smith.langchain.com" not in settings.langsmith_endpoint:
        host = "https://smith.langchain.com"
    return f"{host}/projects/p/{quote(settings.langsmith_project)}"
