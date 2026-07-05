import ky, { HTTPError } from "ky"
import { z } from "zod"
import type { IndexResult, QueryResult } from "../types"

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

export const makeApi = (baseUrl: string, queryTimeoutSeconds = defaultQueryTimeoutSeconds) => {
  const client = ky.create({
    prefix: baseUrl,
    timeout: 20_000,
    retry: 0,
  })

  const parseError = async (error: unknown): Promise<ApiClientError> => {
    if (error instanceof HTTPError) {
      const text = await error.response.text()
      return new ApiClientError(text || error.message, error.response.status)
    }
    if (error instanceof Error) {
      return new ApiClientError(error.message, null)
    }
    return new ApiClientError("알 수 없는 API 오류입니다.", null)
  }

  return {
    health: async (): Promise<boolean> => {
      try {
        const payload = healthSchema.parse(await client.get("health").json())
        return payload.ok
      } catch (error) {
        throw await parseError(error)
      }
    },
    indexDocuments: async (paths: readonly string[]): Promise<IndexResult> => {
      try {
        const payload = indexResponseSchema.parse(
          await client
            .post("documents/index", {
              json: {
                paths,
                collection: "local_docs",
              },
            })
            .json(),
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
    query: async (question: string): Promise<QueryResult> => {
      try {
        const payload = queryResponseSchema.parse(
          await client
            .post("query", {
              timeout: getQueryTimeoutMs(queryTimeoutSeconds),
              json: {
                question,
                collection: "local_docs",
                top_k: 4,
              },
            })
            .json(),
        )
        return {
          answer: payload.answer,
          sources: payload.sources.map((source) => ({
            path: source.path,
            chunkId: source.chunk_id,
            text: source.text,
          })),
          logSummary: payload.log_summary,
        }
      } catch (error) {
        throw await parseError(error)
      }
    },
  }
}
