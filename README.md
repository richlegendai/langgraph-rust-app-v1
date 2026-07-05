# Local Codex RAG Desktop

Tauri v2, React, Python FastAPI sidecar로 구성한 로컬 문서 기반 Codex CLI RAG 데스크톱 앱입니다.
RAG 실행 흐름은 기본적으로 LangGraph `StateGraph`를 사용합니다.

## 구성

- `src/`: React 웹뷰 UI
- `src-tauri/`: Tauri v2 Rust 백엔드, 설정 저장, sidecar 상태 확인, sidecar 실행 권한
- `sidecar/src/local_codex_rag/`: FastAPI sidecar, 문서 인덱싱, 검색, Codex CLI wrapper
- `tests/`: sidecar API와 wrapper 계약 테스트

## 개발 실행

```bash
bun install
uv sync --extra dev
bun run tauri:dev
```

기본 개발 실행은 in-memory vector store와 LangGraph workflow를 사용합니다.
실제 ChromaDB와 HuggingFace embedding을 사용하려면 다음을 먼저 실행합니다.

```bash
uv sync --extra dev --extra rag
LOCAL_CODEX_RAG_VECTOR_BACKEND=chroma LOCAL_CODEX_RAG_WORKFLOW_BACKEND=langgraph uv run uvicorn local_codex_rag.main:app --app-dir sidecar/src --host 127.0.0.1 --port 8765
```

## Workflow

기본 workflow backend는 `langgraph`입니다. sidecar는 `retrieve_context`, `build_prompt`, `call_codex_cli` 노드를 LangGraph `StateGraph`로 연결해 실행합니다.

LangSmith tracing은 기본적으로 켜져 있지만, `LANGSMITH_API_KEY` 환경변수가 없으면 sidecar가 trace 전송을 비활성화하고 query 로그에 이유를 남깁니다.

```bash
export LANGSMITH_API_KEY="lsv2_..."
bun run tauri:dev
```

앱의 `설정` 탭에서 다음 값을 바꿀 수 있습니다.

- `LangSmith tracing`: trace 전송 사용 여부
- `LangSmith project`: LangSmith에 표시될 project 이름, 기본값은 `local-codex-rag-desktop`
- `LangSmith API key env`: API 키를 읽을 환경 변수 이름, 기본값은 `LANGSMITH_API_KEY`
- `LangSmith endpoint`: 기본값은 `https://api.smith.langchain.com`

테스트나 문제 분리를 위해 순차 실행이 필요할 때만 다음처럼 override합니다.

```bash
LOCAL_CODEX_RAG_WORKFLOW_BACKEND=sequential bun run sidecar
```

## 검증

```bash
uv run pytest
bun run typecheck
bun run build
cargo check --manifest-path src-tauri/Cargo.toml
```

## Codex CLI 정책

sidecar는 Codex CLI를 답변 생성 전용 subprocess로 호출합니다. prompt에는 파일 생성, 파일 수정, 명령 실행 금지 문구가 항상 포함됩니다.

기본 명령은 다음과 같으며 stdin으로 prompt를 전달합니다.

```bash
codex exec --skip-git-repo-check --ignore-rules --ignore-user-config --ephemeral --sandbox read-only --cd /tmp -
```

`--ignore-rules`, `--ignore-user-config`, `--cd /tmp`는 앱 답변이 현재 프로젝트의 AGENTS.md, 사용자 Codex 설정, 응답 템플릿 규칙을 읽지 않게 격리합니다. 이 옵션이 없으면 로컬 Codex CLI가 RAG 답변 뒤에 Q1-Q10 같은 작업용 후속 질문 템플릿을 붙일 수 있습니다.

## 답변 backend 설정

기본값은 `Local Codex CLI`입니다. 이 모드는 로컬에 설치된 `codex` CLI를 subprocess로 호출하므로 OpenAI API 키를 앱 코드에 저장하지 않습니다.

`OpenAI API` 모드를 쓰려면 실행 전에 API 키를 환경 변수로 설정합니다.

```bash
export OPENAI_API_KEY="sk-..."
bun run tauri:dev
```

앱의 `설정` 탭에서 다음 값을 바꿀 수 있습니다.

- `답변 backend`: `Local Codex CLI` 또는 `OpenAI API`
- `Codex CLI 명령`: Local Codex CLI 모드에서 실행할 명령
- `OpenAI model`: OpenAI API 모드에서 사용할 모델
- `OpenAI API key env`: API 키를 읽을 환경 변수 이름, 기본값은 `OPENAI_API_KEY`
- `Timeout seconds`: Codex CLI 또는 OpenAI API 호출 제한 시간

OpenAI API 모드에서는 sidecar가 검색된 문서 조각으로 같은 RAG prompt를 만든 뒤, OpenAI Responses API에 `input`으로 전달합니다. 응답 본문은 `response.output_text`를 사용합니다.
