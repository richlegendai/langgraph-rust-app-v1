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
