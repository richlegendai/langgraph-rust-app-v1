# Local Codex RAG Desktop Roadmap

## v0 - Python CLI 검증

목표: Tauri 없이 RAG 핵심 흐름이 실제로 작동하는지 먼저 확인합니다.

### 포함 범위

- `examples/`의 Markdown, TXT 문서 로딩
- 문서 chunk 분할
- HuggingFace local embedding
- ChromaDB `PersistentClient`
- 질문 입력
- top-k 검색
- Codex CLI wrapper 호출
- stdout, stderr, timeout 처리

### 완료 기준

- 예시 문서 2개를 인덱싱한다.
- 같은 질문에 대해 관련 chunk가 검색된다.
- Codex CLI가 성공하면 답변이 출력된다.
- Codex CLI 실패 시 return code와 stderr 기반 오류가 출력된다.

### 제외 범위

- Tauri UI
- FastAPI sidecar
- PDF 처리
- 앱 패키징

## v1 - Tauri MVP

목표: Python sidecar와 Tauri UI를 연결해 사용 가능한 데스크톱 앱 형태를 만듭니다.

### 포함 범위

- Tauri v2 프로젝트 구성
- React UI
- Python FastAPI sidecar
- sidecar health check
- 문서 인덱싱 화면
- 질문 입력과 답변 화면
- 참조 chunk 표시
- 설정 화면
- ChromaDB persistence
- Codex CLI path와 timeout 설정

### 완료 기준

- 앱 실행 시 sidecar 상태를 확인한다.
- 예시 문서를 UI에서 인덱싱한다.
- UI 질문 입력 후 답변과 근거 chunk가 표시된다.
- Codex CLI 실패와 sidecar 실패가 UI에 명확히 표시된다.
- `src-tauri/capabilities/default.json`에 sidecar 실행 권한이 명시된다.

### 제외 범위

- 자동 업데이트
- 코드 서명
- 배포 채널 운영
- 멀티 계정
- 원격 vector DB

## v2 - 패키징과 운영 확장

목표: 데모 앱을 배포 가능한 형태로 다듬고 문서 처리 범위를 확장합니다.

### 포함 후보

- macOS app과 dmg 빌드
- Windows installer 검토
- Linux AppImage 검토
- Tauri updater
- PDF 인덱싱
- 질의응답 로그 export
- 설정 import, export
- LangGraph workflow tracing
- ChromaDB collection reset 기능

### 완료 기준

- 최소 macOS 개발 머신에서 앱 패키징이 가능하다.
- sidecar binary가 패키징된 앱에서 실행된다.
- 사용자 설정과 ChromaDB 데이터가 앱 재실행 후 유지된다.
- PDF 처리를 도입할 경우 실패한 파일과 성공한 파일이 분리 보고된다.

## 리스크 관리

- Codex CLI 명령 형식은 사용자의 설치 버전에 따라 달라질 수 있으므로 v0에서 `codex --help` 기반으로 확정합니다.
- Codex CLI가 대화형 실행만 지원하면 자동화가 막힐 수 있으므로 비대화형 실행 가능 여부를 먼저 검증합니다.
- ChromaDB embedded mode는 단일 sidecar writer를 기본으로 하며, 다중 프로세스 동시 쓰기는 금지합니다.
- Tauri sidecar 권한은 최소 권한 원칙으로 구성하고 임의 shell 실행을 열지 않습니다.

## 문서와 구현 동기화 기준

- PRD의 MVP 범위가 바뀌면 TRD의 API 계약과 ROADMAP의 v1 범위를 함께 수정합니다.
- TRD의 저장 경로가 바뀌면 `.gitignore`와 ROADMAP 검증 기준도 함께 확인합니다.
- Codex CLI wrapper 정책이 바뀌면 PRD 성공 기준과 TRD 실패 처리 항목을 함께 수정합니다.
