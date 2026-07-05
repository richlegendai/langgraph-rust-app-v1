from dataclasses import dataclass


class RagAppError(Exception):
    pass


@dataclass(slots=True)
class UnsupportedDocumentError(RagAppError):
    path: str

    def __str__(self) -> str:
        return f"unsupported document type: {self.path}"


@dataclass(slots=True)
class DocumentReadError(RagAppError):
    path: str
    detail: str

    def __str__(self) -> str:
        return f"failed to read {self.path}: {self.detail}"


@dataclass(slots=True)
class DependencyUnavailableError(RagAppError):
    package: str
    detail: str

    def __str__(self) -> str:
        return f"{self.package} is unavailable: {self.detail}"


@dataclass(slots=True)
class CodexCliError(RagAppError):
    return_code: int | None
    stderr: str
    stdout: str

    def __str__(self) -> str:
        code = "timeout" if self.return_code is None else str(self.return_code)
        detail = self.stderr.strip() or "stderr was empty"
        return f"Codex CLI failed with {code}: {detail}"


@dataclass(slots=True)
class OpenAiApiError(RagAppError):
    detail: str

    def __str__(self) -> str:
        return f"OpenAI API failed: {self.detail}"
