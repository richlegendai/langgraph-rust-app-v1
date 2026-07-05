export type ServiceState = "checking" | "online" | "offline"

export type AnswerBackend = "codex_cli" | "openai_api"

export type SettingsForm = {
  readonly answerBackend: AnswerBackend
  readonly codexCommand: string
  readonly timeoutSeconds: number
  readonly chromaPath: string
  readonly embeddingModel: string
  readonly openaiModel: string
  readonly openaiApiKeyEnv: string
  readonly langsmithTracing: boolean
  readonly langsmithProject: string
  readonly langsmithApiKeyEnv: string
  readonly langsmithEndpoint: string
  readonly sidecarUrl: string
}

export type IndexResult = {
  readonly indexedFiles: number
  readonly indexedChunks: number
  readonly collection: string
}

export type SourceChunk = {
  readonly path: string
  readonly chunkId: string
  readonly text: string
}

export type QueryResult = {
  readonly answer: string
  readonly sources: readonly SourceChunk[]
  readonly logSummary: string
  readonly nodeRuns: readonly WorkflowNodeRun[]
  readonly traceUrl: string | null
}

export type WorkflowNodeRun = {
  readonly nodeId: string
  readonly label: string
  readonly durationMs: number
  readonly status: "completed"
}

export type WorkflowGraphNode = {
  readonly nodeId: string
  readonly label: string
  readonly description: string
}

export type WorkflowGraphEdge = {
  readonly source: string
  readonly target: string
}

export type WorkflowGraph = {
  readonly nodes: readonly WorkflowGraphNode[]
  readonly edges: readonly WorkflowGraphEdge[]
  readonly mermaid: string
}
