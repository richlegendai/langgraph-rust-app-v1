import { Save } from "lucide-react"
import type { SettingsForm } from "../types"

type SettingsViewProps = {
  readonly settings: SettingsForm
  readonly onSettingsChange: (settings: SettingsForm) => void
  readonly onPersistSettings: () => void
}

export const SettingsView = ({
  settings,
  onSettingsChange,
  onPersistSettings,
}: SettingsViewProps) => (
  <section className="workspace">
    <div className="panel settings-grid">
      <label className="field">
        <span>답변 backend</span>
        <select
          value={settings.answerBackend}
          onChange={(event) =>
            onSettingsChange({
              ...settings,
              answerBackend: event.target.value === "openai_api" ? "openai_api" : "codex_cli",
            })
          }
        >
          <option value="codex_cli">Local Codex CLI</option>
          <option value="openai_api">OpenAI API</option>
        </select>
      </label>
      <label className="field">
        <span>Codex CLI 명령</span>
        <input
          value={settings.codexCommand}
          onChange={(event) => onSettingsChange({ ...settings, codexCommand: event.target.value })}
        />
      </label>
      <label className="field">
        <span>Timeout seconds</span>
        <input
          min={10}
          type="number"
          value={settings.timeoutSeconds}
          onChange={(event) =>
            onSettingsChange({ ...settings, timeoutSeconds: Number(event.target.value) })
          }
        />
      </label>
      <label className="field">
        <span>ChromaDB path</span>
        <input
          value={settings.chromaPath}
          onChange={(event) => onSettingsChange({ ...settings, chromaPath: event.target.value })}
        />
      </label>
      <label className="field">
        <span>Embedding model</span>
        <input
          value={settings.embeddingModel}
          onChange={(event) =>
            onSettingsChange({ ...settings, embeddingModel: event.target.value })
          }
        />
      </label>
      <label className="field">
        <span>OpenAI model</span>
        <input
          value={settings.openaiModel}
          onChange={(event) => onSettingsChange({ ...settings, openaiModel: event.target.value })}
        />
      </label>
      <label className="field">
        <span>OpenAI API key env</span>
        <input
          value={settings.openaiApiKeyEnv}
          onChange={(event) =>
            onSettingsChange({ ...settings, openaiApiKeyEnv: event.target.value })
          }
        />
      </label>
      <label className="field checkbox-field">
        <input
          checked={settings.langsmithTracing}
          type="checkbox"
          onChange={(event) =>
            onSettingsChange({ ...settings, langsmithTracing: event.target.checked })
          }
        />
        <span>LangSmith tracing</span>
      </label>
      <label className="field">
        <span>LangSmith project</span>
        <input
          value={settings.langsmithProject}
          onChange={(event) =>
            onSettingsChange({ ...settings, langsmithProject: event.target.value })
          }
        />
      </label>
      <label className="field">
        <span>LangSmith API key env</span>
        <input
          value={settings.langsmithApiKeyEnv}
          onChange={(event) =>
            onSettingsChange({ ...settings, langsmithApiKeyEnv: event.target.value })
          }
        />
      </label>
      <label className="field">
        <span>LangSmith endpoint</span>
        <input
          value={settings.langsmithEndpoint}
          onChange={(event) =>
            onSettingsChange({ ...settings, langsmithEndpoint: event.target.value })
          }
        />
      </label>
      <label className="field">
        <span>Sidecar URL</span>
        <input
          value={settings.sidecarUrl}
          onChange={(event) => onSettingsChange({ ...settings, sidecarUrl: event.target.value })}
        />
      </label>
      <button className="primary-button" type="button" onClick={onPersistSettings}>
        <Save size={16} />
        설정 저장
      </button>
    </div>
  </section>
)
