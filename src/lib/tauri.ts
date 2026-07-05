import { z } from "zod"
import type { SettingsForm } from "../types"

const appConfigSchema = z.object({
  answer_backend: z.union([z.literal("codex_cli"), z.literal("openai_api")]),
  codex_command: z.string(),
  timeout_seconds: z.number(),
  chroma_path: z.string(),
  embedding_model: z.string(),
  openai_model: z.string(),
  openai_api_key_env: z.string(),
  langsmith_tracing: z.boolean(),
  langsmith_project: z.string(),
  langsmith_api_key_env: z.string(),
  langsmith_endpoint: z.string(),
  sidecar_url: z.string(),
})

const sidecarStatusSchema = z.object({
  online: z.boolean(),
  detail: z.string(),
})

export const isTauriRuntime = (): boolean => "__TAURI_INTERNALS__" in window

export const readAppConfig = async (): Promise<SettingsForm | null> => {
  if (!isTauriRuntime()) {
    return null
  }

  const { invoke } = await import("@tauri-apps/api/core")
  const payload = appConfigSchema.parse(await invoke("read_app_config"))
  return {
    answerBackend: payload.answer_backend,
    codexCommand: payload.codex_command,
    timeoutSeconds: payload.timeout_seconds,
    chromaPath: payload.chroma_path,
    embeddingModel: payload.embedding_model,
    openaiModel: payload.openai_model,
    openaiApiKeyEnv: payload.openai_api_key_env,
    langsmithTracing: payload.langsmith_tracing,
    langsmithProject: payload.langsmith_project,
    langsmithApiKeyEnv: payload.langsmith_api_key_env,
    langsmithEndpoint: payload.langsmith_endpoint,
    sidecarUrl: payload.sidecar_url,
  }
}

export const saveAppConfig = async (settings: SettingsForm): Promise<void> => {
  if (!isTauriRuntime()) {
    return
  }

  const { invoke } = await import("@tauri-apps/api/core")
  await invoke("save_app_config", {
    config: {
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
      sidecar_url: settings.sidecarUrl,
    },
  })
}

export const startSidecar = async (): Promise<string | null> => {
  if (!isTauriRuntime()) {
    return null
  }

  const { invoke } = await import("@tauri-apps/api/core")
  const payload = sidecarStatusSchema.parse(await invoke("start_sidecar"))
  return payload.detail
}

export const readSidecarStatus = async (sidecarUrl: string): Promise<string | null> => {
  if (!isTauriRuntime()) {
    return null
  }

  const { invoke } = await import("@tauri-apps/api/core")
  const payload = sidecarStatusSchema.parse(await invoke("sidecar_status", { sidecarUrl }))
  return payload.online ? "online" : payload.detail
}
