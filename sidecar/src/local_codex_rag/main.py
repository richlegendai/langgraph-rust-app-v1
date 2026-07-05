from pathlib import Path
from shlex import split as split_command
from shutil import which

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from local_codex_rag.errors import (
    CodexCliError,
    DependencyUnavailableError,
    OpenAiApiError,
    RagAppError,
)
from local_codex_rag.models import (
    HealthResponse,
    IndexDocumentsRequest,
    IndexDocumentsResponse,
    QueryRequest,
    QueryResponse,
    RuntimeSettingsRequest,
    SettingsValidationRequest,
    SettingsValidationResponse,
    WorkflowGraphEdgeResponse,
    WorkflowGraphNodeResponse,
    WorkflowGraphResponse,
)
from local_codex_rag.service import RagService, create_service
from local_codex_rag.settings import AppSettings, get_settings
from local_codex_rag.workflow import get_workflow_graph


def validate_codex_command(codex_command: str) -> None:
    command = split_command(codex_command)
    if not command:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Codex command is empty",
        )
    executable = command[0]
    if which(executable) is None and not Path(executable).exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Codex executable not found: {executable}",
        )


def create_app(settings: AppSettings | None = None, service: RagService | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(
        title="Local Codex RAG Sidecar",
    )
    app.state.settings = resolved_settings
    app.state.service = service
    register_middleware(app)
    register_error_handlers(app)
    register_document_routes(app, resolved_settings)
    register_settings_routes(app, resolved_settings)
    return app


def register_middleware(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:1420", "tauri://localhost"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RagAppError)
    async def handle_rag_error(_: Request, exc: RagAppError) -> JSONResponse:
        if isinstance(exc, DependencyUnavailableError):
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        elif isinstance(exc, CodexCliError | OpenAiApiError):
            code = status.HTTP_502_BAD_GATEWAY
        else:
            code = status.HTTP_400_BAD_REQUEST
        return JSONResponse(status_code=code, content={"detail": str(exc)})


def register_document_routes(app: FastAPI, resolved_settings: AppSettings) -> None:
    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(ok=True, service=resolved_settings.service_name)

    @app.post("/documents/index", response_model=IndexDocumentsResponse)
    def index_documents(payload: IndexDocumentsRequest) -> IndexDocumentsResponse:
        return resolve_service(app).index_documents(
            paths=payload.paths,
            collection=payload.collection,
        )

    @app.post("/query", response_model=QueryResponse)
    def query(payload: QueryRequest) -> QueryResponse:
        return resolve_service(app).query(
            question=payload.question,
            collection=payload.collection,
            top_k=payload.top_k,
        )

    @app.get("/workflow/graph", response_model=WorkflowGraphResponse)
    def workflow_graph() -> WorkflowGraphResponse:
        nodes, edges, mermaid = get_workflow_graph()
        return WorkflowGraphResponse(
            nodes=tuple(
                WorkflowGraphNodeResponse(
                    node_id=node.node_id,
                    label=node.label,
                    description=node.description,
                )
                for node in nodes
            ),
            edges=tuple(
                WorkflowGraphEdgeResponse(source=edge.source, target=edge.target) for edge in edges
            ),
            mermaid=mermaid,
        )


def register_settings_routes(app: FastAPI, resolved_settings: AppSettings) -> None:
    @app.post("/settings/validate", response_model=SettingsValidationResponse)
    def validate_settings(payload: SettingsValidationRequest) -> SettingsValidationResponse:
        validate_codex_command(payload.codex_command)
        payload.chroma_path.parent.mkdir(parents=True, exist_ok=True)
        return SettingsValidationResponse(ok=True, detail="settings are valid")

    @app.post("/settings/apply", response_model=SettingsValidationResponse)
    def apply_settings(payload: RuntimeSettingsRequest) -> SettingsValidationResponse:
        match payload.answer_backend:
            case "codex_cli":
                validate_codex_command(payload.codex_command)
            case "openai_api":
                pass

        current = app.state.settings
        if not isinstance(current, AppSettings):
            current = resolved_settings
        app.state.settings = AppSettings(
            service_name=current.service_name,
            vector_backend=current.vector_backend,
            workflow_backend=current.workflow_backend,
            answer_backend=payload.answer_backend,
            chroma_path=payload.chroma_path,
            embedding_model=payload.embedding_model,
            codex_command=payload.codex_command,
            openai_model=payload.openai_model,
            openai_api_key_env=payload.openai_api_key_env,
            langsmith_tracing=payload.langsmith_tracing,
            langsmith_project=payload.langsmith_project,
            langsmith_api_key_env=payload.langsmith_api_key_env,
            langsmith_endpoint=payload.langsmith_endpoint,
            timeout_seconds=payload.timeout_seconds,
            max_context_chars=current.max_context_chars,
        )
        app.state.service = None
        return SettingsValidationResponse(ok=True, detail="settings applied")


def resolve_service(app: FastAPI) -> RagService:
    service = app.state.service
    if isinstance(service, RagService):
        return service
    settings = app.state.settings
    if not isinstance(settings, AppSettings):
        settings = get_settings()
    created = create_service(settings)
    app.state.service = created
    return created


app = create_app()
