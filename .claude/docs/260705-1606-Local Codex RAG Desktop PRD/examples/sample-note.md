# Codex CLI RAG 실습 노트

Local Codex RAG Desktop은 로컬 문서를 검색한 뒤 Codex CLI를 답변 생성기로 호출하는 데스크톱 앱 실습 프로젝트입니다.

핵심 구조는 Tauri UI, Rust backend, Python FastAPI sidecar, LangGraph workflow, ChromaDB, Codex CLI wrapper로 나뉩니다.

Python sidecar는 문서 인덱싱, embedding 생성, vector search, prompt 생성, Codex CLI 호출을 담당합니다. Tauri는 앱 화면, 로컬 프로세스 관리, 설정 저장, sidecar 상태 확인을 담당합니다.

Codex CLI는 파일을 수정하는 코딩 에이전트가 아니라, 검색된 문서 조각을 기반으로 답변 텍스트만 생성하는 구성으로 제한합니다.

MVP에서는 Markdown과 TXT 파일만 인덱싱합니다. PDF 처리는 후속 단계에서 추가합니다.
