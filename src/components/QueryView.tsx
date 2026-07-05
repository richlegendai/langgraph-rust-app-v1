import { Search } from "lucide-react"
import type { QueryResult } from "../types"

type QueryViewProps = {
  readonly question: string
  readonly queryResult: QueryResult | null
  readonly isAsking: boolean
  readonly sidecarReady: boolean
  readonly onQuestionChange: (value: string) => void
  readonly onAskQuestion: () => void
}

export const QueryView = ({
  question,
  queryResult,
  isAsking,
  sidecarReady,
  onQuestionChange,
  onAskQuestion,
}: QueryViewProps) => (
  <section className="workspace split">
    <div className="panel">
      <label className="field">
        <span>질문</span>
        <textarea value={question} onChange={(event) => onQuestionChange(event.target.value)} />
      </label>
      <button
        className="primary-button"
        type="button"
        onClick={onAskQuestion}
        disabled={isAsking || !sidecarReady || question.trim().length === 0}
      >
        <Search size={16} />
        {isAsking ? "답변 생성 중" : sidecarReady ? "답변 생성" : "sidecar offline"}
      </button>
    </div>
    <div className="panel answer-panel">
      <p className="eyebrow">Answer</p>
      <div className="answer-box">
        {queryResult?.answer ?? "인덱싱 후 질문을 입력하면 답변이 표시됩니다."}
      </div>
      {queryResult !== null ? (
        <>
          <p className="log-summary">{queryResult.logSummary}</p>
          <div className="sources">
            {queryResult.sources.map((source) => (
              <article key={source.chunkId}>
                <strong>{source.path}</strong>
                <p>{source.text}</p>
              </article>
            ))}
          </div>
        </>
      ) : null}
    </div>
  </section>
)
