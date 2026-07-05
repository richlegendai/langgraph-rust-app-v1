from pathlib import Path
from shlex import split as split_command
from shutil import which

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from local_codex_rag.errors import CodexCliError, DependencyUnavailableError, RagAppError
from local_codex_rag.models import (
    HealthResponse,
    IndexDocumentsRequest,
    IndexDocumentsResponse,
    QueryRequest,
    QueryResponse,
    SettingsValidationRequest,
    SettingsValidationResponse,
)
from local_codex_rag.service import RagService, create_service
from local_codex_rag.settings import AppSettings, get_settings


def create_app(settings: AppSettings | None = None, service: RagService | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(
        title="Local Codex RAG Sidecar",
    )
    app.state.settings = resolved_settings
    app.state.service = service
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:1420", "tauri://localhost"],
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(RagAppError)
    async def handle_rag_error(_: Request, exc: RagAppError) -> JSONResponse:
        if isinstance(exc, DependencyUnavailableError):
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        elif isinstance(exc, CodexCliError):
            code = status.HTTP_502_BAD_GATEWAY
        else:
            code = status.HTTP_400_BAD_REQUEST
        return JSONResponse(status_code=code, content={"detail": str(exc)})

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

    @app.post("/settings/validate", response_model=SettingsValidationResponse)
    def validate_settings(payload: SettingsValidationRequest) -> SettingsValidationResponse:
        command = split_command(payload.codex_command)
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
        payload.chroma_path.parent.mkdir(parents=True, exist_ok=True)
        return SettingsValidationResponse(ok=True, detail="settings are valid")

    return app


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
