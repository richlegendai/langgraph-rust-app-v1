import type { SettingsForm } from "./types"

export const samplePaths = [
  ".claude/docs/260705-1606-Local Codex RAG Desktop PRD/examples/sample-note.md",
  ".claude/docs/260705-1606-Local Codex RAG Desktop PRD/examples/sample-faq.txt",
] as const

export const defaultSettings: SettingsForm = {
  answerBackend: "codex_cli",
  codexCommand:
    "codex exec --skip-git-repo-check --ignore-rules --ignore-user-config --ephemeral --sandbox read-only --cd /tmp -",
  timeoutSeconds: 120,
  chromaPath: "data/chroma_db",
  embeddingModel: "sentence-transformers/all-MiniLM-L6-v2",
  openaiModel: "gpt-5.5",
  openaiApiKeyEnv: "OPENAI_API_KEY",
  langsmithTracing: true,
  langsmithProject: "local-codex-rag-desktop",
  langsmithApiKeyEnv: "LANGSMITH_API_KEY",
  langsmithEndpoint: "https://api.smith.langchain.com",
  sidecarUrl: "http://127.0.0.1:8765",
}
