export type ServiceState = "checking" | "online" | "offline"

export type SettingsForm = {
  readonly codexCommand: string
  readonly timeoutSeconds: number
  readonly chromaPath: string
  readonly embeddingModel: string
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
}
