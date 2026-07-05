# Local Codex RAG Desktop TRD

## 1. 기술 개요

MVP는 Tauri v2 데스크톱 앱이 UI와 로컬 프로세스 관리를 담당하고, Python FastAPI sidecar가 RAG 로직을 담당하는 구조입니다. Rust는 운영체제 접근, sidecar 실행, 설정 파일 관리, 안전한 IPC 경계를 담당합니다. Python은 LangGraph, LangChain 문서 처리, ChromaDB, embedding, Codex CLI wrapper를 담당합니다.

```text
Tauri v2 Desktop App
├─ React Webview UI
├─ Rust Backend
│  ├─ sidecar start/stop/status
│  ├─ app config read/write
│  └─ safe command boundary
└─ Python FastAPI Sidecar
   ├─ LangGraph workflow
   ├─ document loader and chunker
   ├─ HuggingFace embedding
   ├─ ChromaDB PersistentClient
   └─ Codex CLI wrapper
```

## 2. 주요 컴포넌트

### React UI

- 문서 목록, 인덱싱 상태, 질문 입력, 답변, 참조 chunk를 표시합니다.
- Tauri `invoke` 또는 HTTP client를 통해 Rust command와 Python FastAPI endpoint를 호출합니다.
- 클릭 가능한 모든 요소는 Tauri 웹뷰 UI 기준에 맞춰 pointer cursor를 사용합니다.

### Rust backend

- Tauri command로 sidecar 상태 확인, 시작, 종료를 제공합니다.
- sidecar 실행은 Tauri shell plugin과 capabilities를 통해 허용된 binary만 실행합니다.
- 임의 shell command 실행을 UI에 노출하지 않습니다.
- 설정 파일에는 Codex CLI 경로, timeout, ChromaDB path, embedding 모델명을 저장합니다.

### Python FastAPI sidecar

- `/health`: sidecar 상태 확인
- `/documents/index`: 문서 인덱싱 실행
- `/query`: 질문 입력 후 RAG 답변 생성
- `/settings/validate`: Codex CLI 경로와 ChromaDB 경로 검증

### LangGraph workflow

LangGraph는 공유 state를 읽고 쓰는 node 기반 workflow로 구성합니다.

```text
input_question
↓
retrieve_context
↓
build_prompt
↓
call_codex_cli
↓
parse_response
↓
return_answer
```

State 예시:

```python
from typing_extensions import TypedDict

class RagState(TypedDict):
    question: str
    retrieved_chunks: list[dict]
    prompt: str
    answer: str
    errors: list[str]
```

## 3. 데이터 저장

### ChromaDB

- Python sidecar에서 `chromadb.PersistentClient(path="data/chroma_db")`를 사용합니다.
- `.gitignore`에 `data/chroma_db/`가 포함되어 있으므로 벡터 데이터는 Git에 올라가지 않습니다.
- 로컬 embedded mode는 단일 sidecar 프로세스에서만 쓰기 작업을 수행합니다.
- 여러 프로세스가 같은 ChromaDB path에 동시에 쓰지 않도록 합니다.

### App data

권장 경로:

```text
data/
├─ chroma_db/
├─ outputs/
└─ app.sqlite
```

MVP에서는 `app.sqlite`를 필수로 사용하지 않습니다. 설정은 Tauri app config 또는 JSON 파일로 시작하고, 대화 이력 저장이 필요해지는 시점에 SQLite를 도입합니다.

## 4. Codex CLI wrapper

Codex CLI는 답변 생성 전용 subprocess로 호출합니다. 명령 템플릿은 사용자의 실제 `codex --help` 결과로 확정해야 합니다.

초기 wrapper 정책:

- `timeout` 기본값은 120초입니다.
- stdout은 답변 후보로 저장합니다.
- stderr는 오류 로그로 저장합니다.
- return code가 0이 아니면 실패로 처리합니다.
- prompt에는 파일 수정, 파일 생성, 명령 실행 금지 문구를 항상 포함합니다.
- Codex CLI 실행 경로는 설정에서 바꿀 수 있게 합니다.

Prompt guardrail:

```text
너는 파일을 수정하지 말고, 아래 문서만 참고해서 답변 텍스트만 출력해.
명령 실행, 파일 생성, 파일 수정은 하지 마.
근거가 부족하면 모른다고 답해.
```

Python wrapper 예시:

```python
import subprocess

def ask_codex(command: list[str], prompt: str, timeout_seconds: int = 120) -> str:
    result = subprocess.run(
        [*command, prompt],
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Codex CLI failed: {result.returncode}")

    return result.stdout.strip()
```

## 5. API 계약

### `GET /health`

응답:

```json
{
  "ok": true,
  "service": "local-codex-rag-sidecar"
}
```

### `POST /documents/index`

요청:

```json
{
  "paths": ["examples/sample-note.md", "examples/sample-faq.txt"],
  "collection": "local_docs"
}
```

응답:

```json
{
  "indexed_files": 2,
  "indexed_chunks": 8,
  "collection": "local_docs"
}
```

### `POST /query`

요청:

```json
{
  "question": "Codex CLI wrapper에서 timeout이 필요한 이유는?",
  "collection": "local_docs",
  "top_k": 4
}
```

응답:

```json
{
  "answer": "timeout은 Codex CLI 프로세스가 대화형 입력 대기나 네트워크 지연으로 멈췄을 때 앱이 무기한 대기하지 않도록 필요합니다.",
  "sources": [
    {
      "path": "examples/sample-faq.txt",
      "chunk_id": "sample-faq-001",
      "text": "Codex CLI 호출에는 timeout과 stderr 처리가 필요합니다."
    }
  ]
}
```

## 6. Tauri 권한 정책

- Tauri v2는 capabilities를 사용해 window 또는 webview별 권한을 제한합니다.
- sidecar 실행은 `src-tauri/capabilities/default.json`에서 `shell:allow-execute` 또는 `shell:allow-spawn`을 명시해야 합니다.
- 허용 대상은 앱에 포함된 sidecar binary로 제한합니다.
- UI에서 임의 command name, shell args를 직접 넘기는 설계는 금지합니다.

권한 개념 예시:

```json
{
  "permissions": [
    "core:default",
    {
      "identifier": "shell:allow-execute",
      "allow": [
        {
          "name": "binaries/local-codex-rag-sidecar",
          "sidecar": true
        }
      ]
    }
  ]
}
```

## 7. 보안 및 실패 처리

- 문서 인덱싱 대상 경로는 사용자가 선택한 폴더 또는 프로젝트 예시 문서로 제한합니다.
- Codex CLI prompt에 포함되는 문서 context는 최대 길이를 제한합니다.
- subprocess stderr는 사용자에게 그대로 길게 노출하지 않고, 요약과 상세 로그 보기로 분리합니다.
- Python sidecar가 죽으면 Tauri UI는 “sidecar offline” 상태를 표시합니다.
- ChromaDB path 쓰기 실패는 조용히 fallback하지 않고 명시 오류로 처리합니다.
- Codex CLI가 없거나 비대화형 명령을 지원하지 않으면 설정 검증에서 차단합니다.

## 8. 구현 순서

1. Python CLI prototype으로 `index`, `query`, `ask_codex`를 검증합니다.
2. FastAPI sidecar로 `/health`, `/documents/index`, `/query`를 구현합니다.
3. Tauri v2 + React 앱을 생성하고 sidecar 실행 권한을 설정합니다.
4. React UI에서 문서 인덱싱과 질문 흐름을 연결합니다.
5. 실패 상태, 로그, 설정 검증을 추가합니다.
6. macOS 개발 빌드에서 sidecar 실행과 질의응답을 수동 검증합니다.

## 9. 공식 문서 근거

- Tauri sidecar: https://v2.tauri.app/develop/sidecar/
- Tauri shell plugin: https://v2.tauri.app/plugin/shell/
- Tauri capabilities: https://v2.tauri.app/security/capabilities/
- LangGraph StateGraph: https://reference.langchain.com/python/langgraph/graph/state/StateGraph
- LangGraph overview: https://docs.langchain.com/oss/python/langgraph/overview
- Chroma PersistentClient: https://docs.trychroma.com/reference/python/client
- Chroma clients: https://docs.trychroma.com/docs/run-chroma/clients
