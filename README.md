# Local Codex RAG Desktop

Tauri v2, React, Python FastAPI sidecar로 구성한 로컬 문서 기반 Codex CLI RAG 데스크톱 앱입니다.
RAG 실행 흐름은 기본적으로 LangGraph `StateGraph`를 사용합니다.

## 요구사항

- macOS
- Bun 1.3 이상
- Python 3.12 이상
- uv
- Rust toolchain
- Codex CLI

OpenAI API backend를 사용할 때만 `OPENAI_API_KEY`가 필요합니다. Local Codex CLI backend만 사용할 때는 OpenAI API 키가 필요하지 않습니다.
LangSmith trace를 전송하려면 `LANGSMITH_API_KEY`가 필요합니다. 키가 없으면 sidecar는 trace 전송만 비활성화하고 앱 실행은 계속합니다.

## 구성

- `src/`: React 웹뷰 UI
- `src-tauri/`: Tauri v2 Rust 백엔드, 설정 저장, sidecar 상태 확인, sidecar 실행 권한
- `sidecar/src/local_codex_rag/`: FastAPI sidecar, 문서 인덱싱, 검색, Codex CLI wrapper
- `tests/`: sidecar API와 wrapper 계약 테스트

## 최초 설치

```bash
bun install
uv sync --extra dev
```

실제 ChromaDB와 HuggingFace embedding backend까지 사용할 때는 `rag` extra를 함께 설치합니다.

```bash
uv sync --extra dev --extra rag
```

## 실행 방법

### Tauri 앱으로 실행

일반 개발 실행은 이 명령을 사용합니다.

```bash
bun run tauri:dev
```

이 모드는 Tauri dev server를 띄우고, 앱 안에서 sidecar를 실행합니다.

- UI: `http://127.0.0.1:1420`
- sidecar: `http://127.0.0.1:8765`
- 앱 창을 닫으면 Tauri 프로세스와 sidecar가 함께 종료됩니다.

### 브라우저에서 분리 실행

웹 UI와 sidecar를 브라우저에서 직접 확인할 때 사용합니다.

```bash
bun run dev
```

이 명령은 `concurrently`로 다음 두 프로세스를 함께 실행합니다.

- `bun run dev:web`: Vite UI, `http://127.0.0.1:1420`
- `bun run sidecar`: FastAPI sidecar, `http://127.0.0.1:8765`

종료는 실행 중인 터미널에서 `Ctrl-C`를 누릅니다.

### sidecar 단독 실행

API만 확인하거나 UI 없이 RAG 동작을 점검할 때 사용합니다.

```bash
bun run sidecar
```

기본값은 in-memory vector store와 LangGraph workflow입니다.

```bash
LOCAL_CODEX_RAG_VECTOR_BACKEND=memory LOCAL_CODEX_RAG_WORKFLOW_BACKEND=langgraph bun run sidecar
```

ChromaDB와 HuggingFace embedding을 사용할 때는 먼저 `rag` extra를 설치한 뒤 실행합니다.

```bash
uv sync --extra dev --extra rag
LOCAL_CODEX_RAG_VECTOR_BACKEND=chroma LOCAL_CODEX_RAG_WORKFLOW_BACKEND=langgraph uv run uvicorn local_codex_rag.main:app --app-dir sidecar/src --host 127.0.0.1 --port 8765
```

## 실행 확인

### 포트 확인

```bash
lsof -nP -iTCP:1420 -sTCP:LISTEN
lsof -nP -iTCP:8765 -sTCP:LISTEN
```

### sidecar health 확인

```bash
curl -sS http://127.0.0.1:8765/health
```

정상 응답 예시는 다음과 같습니다.

```json
{"ok":true,"service":"local-codex-rag-sidecar"}
```

### workflow 그래프 확인

```bash
curl -sS http://127.0.0.1:8765/workflow/graph
```

응답에는 `nodes`, `edges`, `mermaid`가 포함됩니다. 앱의 Workflow 화면은 이 값을 Mermaid 렌더러로 표시합니다.

### 예시 문서 인덱싱

```bash
curl -sS -X POST http://127.0.0.1:8765/documents/index \
  -H 'content-type: application/json' \
  -d '{"paths":[".claude/docs/260705-1606-Local Codex RAG Desktop PRD/examples/sample-note.md",".claude/docs/260705-1606-Local Codex RAG Desktop PRD/examples/sample-faq.txt"],"collection":"local_docs"}'
```

### RAG 질의 확인

```bash
curl -sS -X POST http://127.0.0.1:8765/query \
  -H 'content-type: application/json' \
  -d '{"question":"문서별 메타데이터는 어떤 항목까지 저장할까요?","collection":"local_docs","top_k":4}'
```

응답에는 `answer`, `sources`, `node_runs`, `trace_url`이 포함됩니다. `node_runs`는 LangGraph 노드별 실행 시간 표시용 데이터입니다.

### 종료 확인

Tauri 앱 창을 닫거나 `bun run dev` 터미널에서 `Ctrl-C`를 누른 뒤 다음 명령으로 포트가 비었는지 확인합니다.

```bash
lsof -nP -iTCP:1420 -sTCP:LISTEN || true
lsof -nP -iTCP:8765 -sTCP:LISTEN || true
```

출력이 없으면 UI dev server와 sidecar가 모두 종료된 상태입니다.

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

문서, UI, sidecar, Tauri 백엔드를 모두 확인할 때는 다음 명령을 순서대로 실행합니다.

```bash
uv run pytest
bun run lint
bun run typecheck
bun run test
bun run build
cargo fmt --manifest-path src-tauri/Cargo.toml --check
cargo check --manifest-path src-tauri/Cargo.toml
cargo test --manifest-path src-tauri/Cargo.toml
cargo clippy --manifest-path src-tauri/Cargo.toml --all-targets -- -D warnings
git diff --check
```

빠르게 smoke test만 할 때는 다음 조합으로 충분합니다.

```bash
bun run dev
curl -sS http://127.0.0.1:8765/health
curl -sS http://127.0.0.1:8765/workflow/graph
```

확인 후 `Ctrl-C`로 종료하고 `lsof`로 `1420`, `8765`가 비었는지 확인합니다.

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
