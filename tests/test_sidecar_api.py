from pathlib import Path

from fastapi.testclient import TestClient

from local_codex_rag.main import create_app
from local_codex_rag.service import create_service
from local_codex_rag.settings import AppSettings


def make_client(tmp_path: Path, codex_command: str) -> TestClient:
    settings = AppSettings(
        vector_backend="memory",
        workflow_backend="sequential",
        chroma_path=tmp_path / "chroma_db",
        codex_command=codex_command,
    )
    return TestClient(create_app(settings=settings, service=create_service(settings)))


def test_health_returns_service_name(tmp_path: Path) -> None:
    client = make_client(tmp_path, "python3 -c 'print(\"ok\")'")

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "service": "local-codex-rag-sidecar"}


def test_index_and_query_uses_sources_and_codex_prompt(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    note.write_text("Codex CLI wrapper에는 timeout과 stderr 처리가 필요합니다.", encoding="utf-8")
    command = "python3 -c 'import sys; prompt=sys.stdin.read(); print(\"답변:\" + prompt[:120])' -"
    client = make_client(tmp_path, command)

    index_response = client.post(
        "/documents/index",
        json={"paths": [str(note)], "collection": "local_docs"},
    )
    query_response = client.post(
        "/query",
        json={
            "question": "timeout이 필요한 이유는?",
            "collection": "local_docs",
            "top_k": 1,
        },
    )

    assert index_response.status_code == 200
    assert index_response.json()["indexed_chunks"] == 1
    assert query_response.status_code == 200
    payload = query_response.json()
    assert payload["sources"][0]["path"] == str(note)
    assert "파일 수정" in payload["answer"]


def test_codex_failure_returns_clear_error(tmp_path: Path) -> None:
    note = tmp_path / "note.txt"
    note.write_text("실패 케이스 문서", encoding="utf-8")
    command = "python3 -c 'import sys; print(\"bad\", file=sys.stderr); sys.exit(7)' -"
    client = make_client(tmp_path, command)

    client.post("/documents/index", json={"paths": [str(note)], "collection": "local_docs"})
    response = client.post(
        "/query",
        json={"question": "왜 실패했나요?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 502
    assert "Codex CLI failed with 7" in response.text
