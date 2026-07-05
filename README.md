# Local Codex RAG Desktop

Tauri v2, React, Python FastAPI sidecar로 구성한 로컬 문서 기반 Codex CLI RAG 데스크톱 앱입니다.

## 구성

- `src/`: React 웹뷰 UI
- `src-tauri/`: Tauri v2 Rust 백엔드, 설정 저장, sidecar 상태 확인, sidecar 실행 권한
- `sidecar/src/local_codex_rag/`: FastAPI sidecar, 문서 인덱싱, 검색, Codex CLI wrapper
- `tests/`: sidecar API와 wrapper 계약 테스트

## 개발 실행

```bash
bun install
uv sync --extra dev
LOCAL_CODEX_RAG_VECTOR_BACKEND=memory uv run uvicorn local_codex_rag.main:app --app-dir sidecar/src --host 127.0.0.1 --port 8765
bun run dev
```

실제 ChromaDB와 HuggingFace embedding을 사용하려면 다음을 먼저 실행합니다.

```bash
uv sync --extra dev --extra rag
LOCAL_CODEX_RAG_VECTOR_BACKEND=chroma uv run uvicorn local_codex_rag.main:app --app-dir sidecar/src --host 127.0.0.1 --port 8765
```

## 검증

```bash
uv run pytest
bun run typecheck
bun run build
cargo check --manifest-path src-tauri/Cargo.toml
```

## Codex CLI 정책

sidecar는 Codex CLI를 답변 생성 전용 subprocess로 호출합니다. prompt에는 파일 생성, 파일 수정, 명령 실행 금지 문구가 항상 포함됩니다. 기본 명령은 `codex exec --skip-git-repo-check -`이며 stdin으로 prompt를 전달합니다.
