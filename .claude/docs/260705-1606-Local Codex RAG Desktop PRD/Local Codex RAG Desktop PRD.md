# Local Codex RAG Desktop PRD

## 1. 배경

이 프로젝트는 로컬에 설치된 Codex CLI를 일반 LLM API처럼 직접 호출하는 대신, Tauri 데스크톱 앱과 Python RAG 파이프라인 사이에 안전한 wrapper를 두는 학습용 데스크톱 앱입니다. 사용자는 프로젝트 안의 문서를 넣고, 문서 검색 결과를 기반으로 Codex CLI가 답변을 생성하는 흐름을 검증합니다.

중요한 전제는 “완전한 로컬 LLM”과 “로컬 CLI로 접근하는 외부 추론 서비스”를 구분하는 것입니다. Codex CLI는 사용자의 컴퓨터에서 실행되지만, 실제 추론은 Codex CLI의 인증 및 원격 모델 정책에 따릅니다. 이 앱의 목표는 OpenAI API를 코드에서 직접 호출하지 않는 RAG 데스크톱 워크플로우를 구현하는 것입니다.

## 2. 제품 목표

- 사용자가 로컬 문서를 선택하거나 예시 문서를 인덱싱할 수 있다.
- 앱이 문서를 chunk 단위로 분할하고, 로컬 embedding 모델로 벡터화한다.
- ChromaDB에 벡터와 메타데이터를 저장한다.
- 사용자가 질문을 입력하면 LangGraph workflow가 검색, context 구성, Codex CLI 호출, 답변 반환을 순서대로 실행한다.
- 답변 화면에는 최종 답변과 함께 근거 문서 조각이 표시된다.
- Codex CLI는 답변 생성 전용으로 사용하며, 앱 파일 수정이나 명령 실행을 허용하지 않는다.

## 3. 대상 사용자

- LangGraph와 RAG 구조를 실습하려는 개발자
- Codex CLI를 데스크톱 앱 워크플로우에 연결해 보고 싶은 사용자
- OpenAI API 키를 앱 코드에 직접 넣지 않고 문서 기반 질의응답 앱을 만들고 싶은 사용자
- 향후 Tauri 앱 패키징까지 확장할 포트폴리오형 AI 데스크톱 앱을 준비하는 사용자

## 4. MVP 범위

### 포함

- Tauri v2 데스크톱 앱 구조
- React 기반 웹뷰 UI
- Rust command를 통한 sidecar 상태 관리
- Python FastAPI sidecar
- LangGraph 기반 RAG workflow
- ChromaDB 로컬 persistence
- HuggingFace `sentence-transformers` 기반 로컬 embedding
- Codex CLI wrapper
- Markdown, TXT 문서 인덱싱
- 답변과 근거 문서 조각 표시
- Codex CLI timeout, stderr 저장, 실패 메시지 표시

### 제외

- PDF 인덱싱
- 다중 사용자 계정
- 원격 서버 배포
- OpenAI API 직접 호출
- Codex CLI가 파일을 수정하는 에이전트 모드
- 자동 업데이트, 코드 서명, 배포 채널 운영
- LangSmith 같은 외부 observability 연동

## 5. 핵심 사용자 흐름

1. 사용자가 앱을 실행한다.
2. Tauri가 Python FastAPI sidecar를 시작하거나 상태를 확인한다.
3. 사용자가 예시 문서 또는 로컬 문서 폴더를 선택한다.
4. 앱이 문서를 읽고 chunk로 나눈 뒤 embedding을 생성한다.
5. 앱이 ChromaDB collection에 문서 chunk를 저장한다.
6. 사용자가 질문을 입력한다.
7. LangGraph workflow가 관련 chunk를 검색한다.
8. Codex CLI wrapper가 검색 context와 질문을 조합해 Codex CLI를 비대화형으로 호출한다.
9. 앱이 답변, 참조 chunk, 실행 로그 요약을 화면에 표시한다.

## 6. 주요 화면

### 문서 화면

- 예시 문서 목록
- 로컬 폴더 선택 버튼
- 인덱싱 상태
- 인덱싱 결과 요약

### 질의응답 화면

- 질문 입력창
- 답변 생성 버튼
- 최종 답변 패널
- 참조 문서 조각 목록
- 실패 시 오류 메시지

### 설정 화면

- Codex CLI 실행 경로
- Codex CLI 비대화형 명령 템플릿
- timeout 초 단위 설정
- ChromaDB 저장 경로
- embedding 모델명

## 7. 성공 기준

- 예시 Markdown, TXT 문서를 인덱싱할 수 있다.
- 인덱싱 후 같은 앱 실행 세션에서 질문을 입력하면 관련 문서 조각이 검색된다.
- Codex CLI가 정상 종료하면 답변이 화면에 표시된다.
- Codex CLI가 실패하면 stderr와 return code 기반의 명확한 오류가 표시된다.
- Codex CLI 호출 prompt에는 파일 수정, 명령 실행, 파일 생성 금지 문구가 포함된다.
- 앱 재실행 후에도 ChromaDB persistence 경로의 저장 데이터가 유지된다.

## 8. 실패 조건

- Codex CLI 출력 로그와 실제 답변이 분리되지 않아 UI가 깨진다.
- timeout 없이 Codex CLI 프로세스가 무기한 대기한다.
- Codex CLI prompt가 파일 수정이나 명령 실행을 허용한다.
- ChromaDB 저장 경로가 Git 추적 대상에 들어간다.
- Python sidecar가 실패했는데 Tauri UI가 성공처럼 표시한다.

## 9. 로드맵 요약

- v0: Python CLI로 문서 인덱싱, 검색, Codex CLI 호출을 먼저 검증한다.
- v1: Tauri v2 + React UI + FastAPI sidecar로 MVP 데스크톱 앱을 구성한다.
- v2: 패키징, 자동 업데이트, PDF 처리, 실행 로그 export를 확장한다.

## 10. 공식 문서 근거

- Tauri sidecar 실행 권한: https://v2.tauri.app/develop/sidecar/
- Tauri capabilities: https://v2.tauri.app/security/capabilities/
- Tauri shell plugin permissions: https://v2.tauri.app/plugin/shell/
- LangGraph overview: https://docs.langchain.com/oss/python/langgraph/overview
- LangGraph StateGraph reference: https://reference.langchain.com/python/langgraph/graph/state/StateGraph
- Chroma clients: https://docs.trychroma.com/docs/run-chroma/clients
- Chroma Python client reference: https://docs.trychroma.com/reference/python/client
