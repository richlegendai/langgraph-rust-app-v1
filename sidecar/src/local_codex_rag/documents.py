from dataclasses import dataclass
from pathlib import Path

from local_codex_rag.errors import DocumentReadError, UnsupportedDocumentError

SUPPORTED_SUFFIXES = frozenset({".md", ".txt"})


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    path: str
    chunk_id: str
    text: str


def load_document(path: Path) -> str:
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise UnsupportedDocumentError(path=str(path))

    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise DocumentReadError(path=str(path), detail=str(exc)) from exc


def split_document(path: Path, text: str, chunk_chars: int = 900) -> tuple[DocumentChunk, ...]:
    normalized = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if normalized == "":
        return ()

    chunks: list[DocumentChunk] = []
    start = 0
    index = 1

    while start < len(normalized):
        end = min(start + chunk_chars, len(normalized))
        text_slice = normalized[start:end]
        chunk = DocumentChunk(
            path=str(path),
            chunk_id=f"{path.stem}-{index:03d}",
            text=text_slice,
        )
        chunks.append(chunk)
        start = end
        index += 1

    return tuple(chunks)


def load_chunks(paths: tuple[Path, ...]) -> tuple[DocumentChunk, ...]:
    chunks: list[DocumentChunk] = []
    for path in paths:
        chunks.extend(split_document(path, load_document(path)))
    return tuple(chunks)
