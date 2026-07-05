import ky, { HTTPError } from "ky"
import { z } from "zod"
import type { IndexResult, QueryResult, SettingsForm, WorkflowGraph } from "../types"

const healthSchema = z.object({
  ok: z.boolean(),
  service: z.string(),
})

const indexResponseSchema = z.object({
  indexed_files: z.number(),
  indexed_chunks: z.number(),
  collection: z.string(),
})

const sourceSchema = z.object({
  path: z.string(),
  chunk_id: z.string(),
  text: z.string(),
})

const queryResponseSchema = z.object({
  answer: z.string(),
  sources: z.array(sourceSchema),
  log_summary: z.string(),
  node_runs: z.array(
    z.object({
      node_id: z.string(),
      label: z.string(),
      duration_ms: z.number(),
      status: z.literal("completed"),
    }),
  ),
  trace_url: z.string().nullable(),
})

const workflowGraphSchema = z.object({
  nodes: z.array(
    z.object({
      node_id: z.string(),
      label: z.string(),
      description: z.string(),
    }),
  ),
  edges: z.array(
    z.object({
      source: z.string(),
      target: z.string(),
    }),
  ),
  mermaid: z.string(),
})

const settingsApplyResponseSchema = z.object({
  ok: z.boolean(),
  detail: z.string(),
})

const errorDetailSchema = z.object({
  detail: z.string(),
})

const defaultQueryTimeoutSeconds = 120
const minimumQueryTimeoutSeconds = 30
const queryTimeoutGraceMs = 10_000

export class ApiClientError extends Error {
  public readonly status: number | null

  public constructor(message: string, status: number | null) {
    super(message)
    this.name = "ApiClientError"
    this.status = status
  }
}

export const getQueryTimeoutMs = (timeoutSeconds: number): number => {
  if (!Number.isFinite(timeoutSeconds)) {
    return defaultQueryTimeoutSeconds * 1_000 + queryTimeoutGraceMs
  }

  return Math.max(timeoutSeconds, minimumQueryTimeoutSeconds) * 1_000 + queryTimeoutGraceMs
}

export const extractHttpErrorMessage = async (
  response: Response,
  fallbackMessage: string,
): Promise<string> => {
  let text: string
  try {
    text = await response.clone().text()
  } catch (readError) {
    if (readError instanceof Error) {
      return fallbackMessage
    }
    throw readError
  }

  if (text === "") {
    return fallbackMessage
  }

  try {
    const payload: unknown = JSON.parse(text)
    return errorDetailSchema.parse(payload).detail
  } catch (parseError) {
    if (parseError instanceof Error) {
      return text
    }
    throw parseError
  }
}

const parseJsonResponse = async <T>(response: Response, schema: z.ZodType<T>): Promise<T> => {
  if (!response.ok) {
    throw new ApiClientError(
      await extractHttpErrorMessage(response, response.statusText),
      response.status,
    )
  }

  return schema.parse(await response.json())
}

export const makeApi = (baseUrl: string, queryTimeoutSeconds = defaultQueryTimeoutSeconds) => {
  const client = ky.create({
    prefix: baseUrl,
    timeout: 20_000,
    retry: 0,
  })

  const parseError = async (error: unknown): Promise<ApiClientError> => {
    if (error instanceof HTTPError) {
      const message = await extractHttpErrorMessage(error.response, error.message)
      return new ApiClientError(message, error.response.status)
    }
    if (error instanceof Error) {
      return new ApiClientError(error.message, null)
    }
    return new ApiClientError("알 수 없는 API 오류입니다.", null)
  }

  return {
    health: async (): Promise<boolean> => {
      try {
        const payload = await parseJsonResponse(
          await client.get("health", { throwHttpErrors: false }),
          healthSchema,
        )
        return payload.ok
      } catch (error) {
        throw await parseError(error)
      }
    },
    indexDocuments: async (paths: readonly string[]): Promise<IndexResult> => {
      try {
        const payload = await parseJsonResponse(
          await client.post("documents/index", {
            throwHttpErrors: false,
            json: {
              paths,
              collection: "local_docs",
            },
          }),
          indexResponseSchema,
        )
        return {
          indexedFiles: payload.indexed_files,
          indexedChunks: payload.indexed_chunks,
          collection: payload.collection,
        }
      } catch (error) {
        throw await parseError(error)
      }
    },
    workflowGraph: async (): Promise<WorkflowGraph> => {
      try {
        const payload = await parseJsonResponse(
          await client.get("workflow/graph", { throwHttpErrors: false }),
          workflowGraphSchema,
        )
        return {
          nodes: payload.nodes.map((node) => ({
            nodeId: node.node_id,
            label: node.label,
            description: node.description,
          })),
          edges: payload.edges,
          mermaid: payload.mermaid,
        }
      } catch (error) {
        throw await parseError(error)
      }
    },
    applySettings: async (settings: SettingsForm): Promise<void> => {
      try {
        const payload = await parseJsonResponse(
          await client.post("settings/apply", {
            throwHttpErrors: false,
            json: {
              answer_backend: settings.answerBackend,
              codex_command: settings.codexCommand,
              timeout_seconds: settings.timeoutSeconds,
              chroma_path: settings.chromaPath,
              embedding_model: settings.embeddingModel,
              openai_model: settings.openaiModel,
              openai_api_key_env: settings.openaiApiKeyEnv,
              langsmith_tracing: settings.langsmithTracing,
              langsmith_project: settings.langsmithProject,
              langsmith_api_key_env: settings.langsmithApiKeyEnv,
              langsmith_endpoint: settings.langsmithEndpoint,
            },
          }),
          settingsApplyResponseSchema,
        )
        if (!payload.ok) {
          throw new ApiClientError(payload.detail, null)
        }
      } catch (error) {
        throw await parseError(error)
      }
    },
    query: async (question: string): Promise<QueryResult> => {
      try {
        const payload = await parseJsonResponse(
          await client.post("query", {
            throwHttpErrors: false,
            timeout: getQueryTimeoutMs(queryTimeoutSeconds),
            json: {
              question,
              collection: "local_docs",
              top_k: 4,
            },
          }),
          queryResponseSchema,
        )
        return {
          answer: payload.answer,
          sources: payload.sources.map((source) => ({
            path: source.path,
            chunkId: source.chunk_id,
            text: source.text,
          })),
          logSummary: payload.log_summary,
          nodeRuns: payload.node_runs.map((node) => ({
            nodeId: node.node_id,
            label: node.label,
            durationMs: node.duration_ms,
            status: node.status,
          })),
          traceUrl: payload.trace_url,
        }
      } catch (error) {
        throw await parseError(error)
      }
    },
  }
}
