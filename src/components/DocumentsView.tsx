import { Database, FileText } from "lucide-react"
import type { IndexResult } from "../types"

type DocumentsViewProps = {
  readonly samplePaths: readonly string[]
  readonly indexResult: IndexResult | null
  readonly isIndexing: boolean
  readonly sidecarReady: boolean
  readonly onIndexSamples: () => void
}

export const DocumentsView = ({
  samplePaths,
  indexResult,
  isIndexing,
  sidecarReady,
  onIndexSamples,
}: DocumentsViewProps) => (
  <section className="workspace">
    <div className="panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Documents</p>
          <h2>예시 문서 인덱싱</h2>
        </div>
        <button
          className="primary-button"
          type="button"
          onClick={onIndexSamples}
          disabled={isIndexing || !sidecarReady}
        >
          <Database size={16} />
          {isIndexing ? "인덱싱 중" : sidecarReady ? "예시 문서 인덱싱" : "sidecar offline"}
        </button>
      </div>
      <ul className="file-list">
        {samplePaths.map((path) => (
          <li key={path}>
            <FileText size={16} />
            <span>{path}</span>
          </li>
        ))}
      </ul>
      {indexResult !== null ? (
        <div className="result-grid">
          <strong>{indexResult.indexedFiles}</strong>
          <span>files</span>
          <strong>{indexResult.indexedChunks}</strong>
          <span>chunks</span>
          <strong>{indexResult.collection}</strong>
          <span>collection</span>
        </div>
      ) : null}
    </div>
  </section>
)
