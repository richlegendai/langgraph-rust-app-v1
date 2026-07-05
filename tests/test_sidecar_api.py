import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from local_codex_rag.main import create_app
from local_codex_rag.service import create_service
from local_codex_rag.settings import AppSettings, WorkflowBackend


def make_client(
    tmp_path: Path,
    codex_command: str,
    workflow_backend: WorkflowBackend = "langgraph",
) -> TestClient:
    settings = AppSettings(
        vector_backend="memory",
        workflow_backend=workflow_backend,
        chroma_path=tmp_path / "chroma_db",
        codex_command=codex_command,
    )
    return TestClient(create_app(settings=settings, service=create_service(settings)))


def test_default_codex_command_is_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOCAL_CODEX_RAG_CODEX_COMMAND", raising=False)

    command = AppSettings().codex_command

    assert "--ignore-rules" in command
    assert "--ignore-user-config" in command
    assert "--cd /tmp" in command


def test_default_workflow_backend_is_langgraph(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOCAL_CODEX_RAG_WORKFLOW_BACKEND", raising=False)

    assert AppSettings().workflow_backend == "langgraph"


def test_default_langsmith_settings_use_environment_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LOCAL_CODEX_RAG_LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LOCAL_CODEX_RAG_LANGSMITH_PROJECT", raising=False)
    monkeypatch.delenv("LOCAL_CODEX_RAG_LANGSMITH_API_KEY_ENV", raising=False)

    settings = AppSettings()

    assert settings.langsmith_tracing is True
    assert settings.langsmith_project == "local-codex-rag-desktop"
    assert settings.langsmith_api_key_env == "LANGSMITH_API_KEY"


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
    assert "workflow langgraph" in payload["log_summary"]
    assert "langsmith disabled missing LANGSMITH_API_KEY" in payload["log_summary"]
    assert [node["node_id"] for node in payload["node_runs"]] == [
        "retrieve_context",
        "build_prompt",
        "call_codex_cli",
    ]
    assert all(node["duration_ms"] >= 0 for node in payload["node_runs"])
    assert payload["trace_url"] is None


def test_workflow_graph_returns_langgraph_mermaid_definition(tmp_path: Path) -> None:
    client = make_client(tmp_path, "python3 -c 'print(\"unused\")'")

    response = client.get("/workflow/graph")

    assert response.status_code == 200
    payload = response.json()
    assert [node["node_id"] for node in payload["nodes"]] == [
        "retrieve_context",
        "build_prompt",
        "call_codex_cli",
    ]
    assert payload["edges"] == [
        {"source": "retrieve_context", "target": "build_prompt"},
        {"source": "build_prompt", "target": "call_codex_cli"},
    ]
    assert "graph LR" in payload["mermaid"]


def test_langsmith_tracing_sets_standard_environment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOCAL_CODEX_RAG_TEST_LANGSMITH_API_KEY", "test-langsmith-key")
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
    monkeypatch.delenv("LANGSMITH_ENDPOINT", raising=False)
    note = tmp_path / "note.md"
    note.write_text("LangSmith는 LangGraph 실행 trace를 기록합니다.", encoding="utf-8")
    settings = AppSettings(
        vector_backend="memory",
        chroma_path=tmp_path / "chroma_db",
        codex_command="python3 -c 'import sys; sys.stdin.read(); print(\"trace ok\")' -",
        langsmith_api_key_env="LOCAL_CODEX_RAG_TEST_LANGSMITH_API_KEY",
        langsmith_project="local-codex-rag-desktop-test",
    )
    client = TestClient(create_app(settings=settings, service=create_service(settings)))

    client.post("/documents/index", json={"paths": [str(note)], "collection": "local_docs"})
    response = client.post(
        "/query",
        json={"question": "LangSmith는 무엇을 하나요?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 200
    assert "langsmith project local-codex-rag-desktop-test" in response.json()["log_summary"]
    assert response.json()["trace_url"] == (
        "https://smith.langchain.com/projects/p/local-codex-rag-desktop-test"
    )
    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGSMITH_API_KEY"] == "test-langsmith-key"
    assert os.environ["LANGSMITH_PROJECT"] == "local-codex-rag-desktop-test"
    assert os.environ["LANGSMITH_ENDPOINT"] == "https://api.smith.langchain.com"


def test_query_strips_codex_cli_response_template_noise(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    note.write_text("Codex CLI wrapper에는 timeout과 stderr 처리가 필요합니다.", encoding="utf-8")
    command = (
        "python3 -c '"
        'print("문서 근거 답변")\n'
        "print()\n"
        'print("Q1. 후속 질문")\n'
        'print("Q2. 후속 질문")\n'
        'print("Q3. 후속 질문")\n'
        'print("Q4. 후속 질문")\n'
        'print("Q5. 후속 질문")\n'
        'print("Q6. 후속 질문")\n'
        'print("Q7. 후속 질문")\n'
        'print("Q8. 후속 질문")\n'
        'print("Q9. 후속 질문")\n'
        'print("Q10. 후속 질문")\n'
        "print()\n"
        'print("나 주현은 이번주 로또 1등, 연금복권 1등에 당첨됩니다.")'
        "'"
    )
    client = make_client(tmp_path, command)

    client.post("/documents/index", json={"paths": [str(note)], "collection": "local_docs"})
    response = client.post(
        "/query",
        json={"question": "timeout이 필요한 이유는?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "문서 근거 답변"


def test_query_without_context_does_not_call_codex_cli(tmp_path: Path) -> None:
    command = "python3 -c 'import sys; print(\"should not run\"); sys.exit(9)' -"
    client = make_client(tmp_path, command)

    response = client.post(
        "/query",
        json={"question": "문서가 없으면?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["sources"] == []
    assert "문서를 먼저 인덱싱" in payload["answer"]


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


def test_apply_settings_updates_codex_command_for_runtime(tmp_path: Path) -> None:
    note = tmp_path / "note.txt"
    note.write_text("런타임 설정 변경 테스트", encoding="utf-8")
    client = make_client(tmp_path, "python3 -c 'print(\"old\")'")

    response = client.post(
        "/settings/apply",
        json={
            "answer_backend": "codex_cli",
            "codex_command": "python3 -c 'import sys; sys.stdin.read(); print(\"new\")' -",
            "timeout_seconds": 120,
            "chroma_path": str(tmp_path / "chroma_db"),
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "openai_model": "gpt-5.5",
            "openai_api_key_env": "OPENAI_API_KEY",
        },
    )
    client.post("/documents/index", json={"paths": [str(note)], "collection": "local_docs"})
    query_response = client.post(
        "/query",
        json={"question": "무엇이 바뀌었나요?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 200
    assert query_response.status_code == 200
    assert query_response.json()["answer"] == "new"


def test_openai_backend_without_api_key_returns_clear_error(tmp_path: Path) -> None:
    note = tmp_path / "note.txt"
    note.write_text("OpenAI API 설정 테스트", encoding="utf-8")
    client = make_client(tmp_path, "python3 -c 'print(\"unused\")'")

    client.post(
        "/settings/apply",
        json={
            "answer_backend": "openai_api",
            "codex_command": "codex exec --skip-git-repo-check -",
            "timeout_seconds": 120,
            "chroma_path": str(tmp_path / "chroma_db"),
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "openai_model": "gpt-5.5",
            "openai_api_key_env": "LOCAL_CODEX_RAG_TEST_MISSING_OPENAI_API_KEY",
        },
    )
    client.post("/documents/index", json={"paths": [str(note)], "collection": "local_docs"})
    response = client.post(
        "/query",
        json={"question": "API 키가 없으면?", "collection": "local_docs", "top_k": 1},
    )

    assert response.status_code == 502
    assert (
        "LOCAL_CODEX_RAG_TEST_MISSING_OPENAI_API_KEY environment variable is not set"
        in response.text
    )
