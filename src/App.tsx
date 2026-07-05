import {
  AlertCircle,
  Bot,
  CheckCircle2,
  FileText,
  GitBranch,
  RefreshCw,
  Settings,
} from "lucide-react"
import { useCallback, useEffect, useMemo, useState } from "react"
import { DocumentsView } from "./components/DocumentsView"
import { QueryView } from "./components/QueryView"
import { SettingsView } from "./components/SettingsView"
import { WorkflowView } from "./components/WorkflowView"
import { defaultSettings, samplePaths } from "./config"
import { makeApi } from "./lib/api"
import { formatSidecarError, sidecarOfflineActionMessage } from "./lib/messages"
import { readAppConfig, readSidecarStatus, saveAppConfig, startSidecar } from "./lib/tauri"
import type { IndexResult, QueryResult, ServiceState, SettingsForm, WorkflowGraph } from "./types"

const sidecarStartupAttempts = 16
const sidecarStartupDelayMs = 250

type Tab = "documents" | "qa" | "workflow" | "settings"

const wait = async (durationMs: number): Promise<void> =>
  new Promise((resolve) => window.setTimeout(resolve, durationMs))

export const App = () => {
  const [activeTab, setActiveTab] = useState<Tab>("documents")
  const [settings, setSettings] = useState<SettingsForm>(defaultSettings)
  const [serviceState, setServiceState] = useState<ServiceState>("checking")
  const [statusMessage, setStatusMessage] = useState("sidecar 상태 확인 중")
  const [indexResult, setIndexResult] = useState<IndexResult | null>(null)
  const [queryResult, setQueryResult] = useState<QueryResult | null>(null)
  const [workflowGraph, setWorkflowGraph] = useState<WorkflowGraph | null>(null)
  const [question, setQuestion] = useState("Codex CLI wrapper에서 timeout이 필요한 이유는?")
  const [isIndexing, setIsIndexing] = useState(false)
  const [isAsking, setIsAsking] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const api = useMemo(
    () => makeApi(settings.sidecarUrl, settings.timeoutSeconds),
    [settings.sidecarUrl, settings.timeoutSeconds],
  )
  const sidecarReady = serviceState === "online"

  useEffect(() => {
    void readAppConfig().then((config) => {
      if (config !== null) {
        setSettings(config)
      }
    })
  }, [])

  const refreshHealth = useCallback(async (): Promise<void> => {
    setServiceState("checking")
    setStatusMessage("sidecar 상태 확인 중")
    setErrorMessage(null)

    try {
      await startSidecar()
      let ok = false
      for (let attempt = 0; attempt < sidecarStartupAttempts; attempt += 1) {
        try {
          const tauriStatus = await readSidecarStatus(settings.sidecarUrl)
          if (tauriStatus !== null && tauriStatus !== "online") {
            setServiceState("offline")
            setStatusMessage(tauriStatus)
            return
          }

          ok = await api.health()
          if (ok) {
            break
          }
        } catch (error) {
          if (attempt === sidecarStartupAttempts - 1) {
            throw error
          }
        }
        await wait(sidecarStartupDelayMs)
      }
      setServiceState(ok ? "online" : "offline")
      setStatusMessage(ok ? "sidecar online" : "sidecar offline")
    } catch (error) {
      const message = error instanceof Error ? error.message : "sidecar 연결 실패"
      setServiceState("offline")
      setStatusMessage(formatSidecarError(message))
    }
  }, [api, settings.sidecarUrl])

  useEffect(() => {
    void refreshHealth()
  }, [refreshHealth])

  useEffect(() => {
    if (serviceState !== "online") {
      return
    }

    void api
      .workflowGraph()
      .then(setWorkflowGraph)
      .catch((error: unknown) => {
        setErrorMessage(error instanceof Error ? error.message : "workflow graph 로드 실패")
      })
  }, [api, serviceState])

  const indexSamples = async (): Promise<void> => {
    if (!sidecarReady) {
      setErrorMessage(sidecarOfflineActionMessage)
      return
    }

    setIsIndexing(true)
    setErrorMessage(null)
    setIndexResult(null)

    try {
      const result = await api.indexDocuments(samplePaths)
      setIndexResult(result)
    } catch (error) {
      const message = error instanceof Error ? error.message : "문서 인덱싱 실패"
      setErrorMessage(formatSidecarError(message))
    } finally {
      setIsIndexing(false)
    }
  }

  const askQuestion = async (): Promise<void> => {
    if (!sidecarReady) {
      setErrorMessage(sidecarOfflineActionMessage)
      return
    }

    setIsAsking(true)
    setErrorMessage(null)
    setQueryResult(null)

    try {
      const result = await api.query(question)
      setQueryResult(result)
    } catch (error) {
      const message = error instanceof Error ? error.message : "질의응답 실패"
      setErrorMessage(formatSidecarError(message))
    } finally {
      setIsAsking(false)
    }
  }

  const persistSettings = async (): Promise<void> => {
    setErrorMessage(null)
    try {
      await saveAppConfig(settings)
      await api.applySettings(settings)
      await refreshHealth()
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "설정 저장 실패")
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Local Codex RAG</p>
          <h1>Local Codex RAG Desktop</h1>
          <p className="subtitle">
            문서 인덱싱, 검색, Codex CLI 답변 생성을 한 화면에서 검증합니다.
          </p>
        </div>
        <button
          className="icon-button"
          type="button"
          onClick={refreshHealth}
          aria-label="상태 새로고침"
        >
          <RefreshCw size={18} />
        </button>
      </header>

      <section className={`status-band ${serviceState}`}>
        {serviceState === "online" ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
        <span>{statusMessage}</span>
      </section>

      <nav className="tabs" aria-label="주요 화면">
        <button
          className={activeTab === "documents" ? "active" : ""}
          type="button"
          onClick={() => setActiveTab("documents")}
        >
          <FileText size={16} />
          문서
        </button>
        <button
          className={activeTab === "qa" ? "active" : ""}
          type="button"
          onClick={() => setActiveTab("qa")}
        >
          <Bot size={16} />
          질의응답
        </button>
        <button
          className={activeTab === "workflow" ? "active" : ""}
          type="button"
          onClick={() => setActiveTab("workflow")}
        >
          <GitBranch size={16} />
          Workflow
        </button>
        <button
          className={activeTab === "settings" ? "active" : ""}
          type="button"
          onClick={() => setActiveTab("settings")}
        >
          <Settings size={16} />
          설정
        </button>
      </nav>

      {errorMessage !== null ? <section className="error-panel">{errorMessage}</section> : null}

      {activeTab === "documents" ? (
        <DocumentsView
          samplePaths={samplePaths}
          indexResult={indexResult}
          isIndexing={isIndexing}
          sidecarReady={sidecarReady}
          onIndexSamples={indexSamples}
        />
      ) : null}

      {activeTab === "qa" ? (
        <QueryView
          question={question}
          queryResult={queryResult}
          isAsking={isAsking}
          sidecarReady={sidecarReady}
          onQuestionChange={setQuestion}
          onAskQuestion={askQuestion}
        />
      ) : null}

      {activeTab === "workflow" ? (
        <WorkflowView workflowGraph={workflowGraph} queryResult={queryResult} isAsking={isAsking} />
      ) : null}

      {activeTab === "settings" ? (
        <SettingsView
          settings={settings}
          onSettingsChange={setSettings}
          onPersistSettings={persistSettings}
        />
      ) : null}
    </main>
  )
}
