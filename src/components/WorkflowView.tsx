import { ExternalLink } from "lucide-react"
import { useEffect, useMemo, useRef, useState } from "react"
import type { QueryResult, WorkflowGraph } from "../types"

type WorkflowViewProps = {
  readonly workflowGraph: WorkflowGraph | null
  readonly queryResult: QueryResult | null
  readonly isAsking: boolean
}

const formatDuration = (durationMs: number): string => `${durationMs.toFixed(2)} ms`

const escapeMermaidLabel = (label: string): string =>
  label.replaceAll("\\", "\\\\").replaceAll('"', '\\"').replaceAll("[", "(").replaceAll("]", ")")

const buildMermaidDefinition = (
  workflowGraph: WorkflowGraph,
  queryResult: QueryResult | null,
  activeNodeId: string | null,
): string => {
  const nodeLines = workflowGraph.nodes.map((node) => {
    return `  ${node.nodeId}["${escapeMermaidLabel(node.label)}"]`
  })
  const edgeLines = workflowGraph.edges.map((edge) => `  ${edge.source} --> ${edge.target}`)
  const completedLines = queryResult?.nodeRuns.map((run) => `  class ${run.nodeId} completed`) ?? []
  const activeLine = activeNodeId === null ? [] : [`  class ${activeNodeId} active`]

  return [
    "graph LR",
    ...nodeLines,
    ...edgeLines,
    "  classDef completed fill:#f0fdf4,stroke:#16a34a,color:#14532d,stroke-width:2px",
    "  classDef active fill:#eff6ff,stroke:#2563eb,color:#1e3a8a,stroke-width:3px",
    ...completedLines,
    ...activeLine,
  ].join("\n")
}

export const WorkflowView = ({ workflowGraph, queryResult, isAsking }: WorkflowViewProps) => {
  const graphRef = useRef<HTMLDivElement | null>(null)
  const renderSequenceRef = useRef(0)
  const [renderError, setRenderError] = useState<string | null>(null)
  const renderId = useMemo(() => `workflow-graph-${crypto.randomUUID()}`, [])
  const activeNodeId = isAsking ? "call_codex_cli" : null
  const definition = useMemo(() => {
    if (workflowGraph === null) {
      return ""
    }
    return buildMermaidDefinition(workflowGraph, queryResult, activeNodeId)
  }, [workflowGraph, queryResult, activeNodeId])

  useEffect(() => {
    if (graphRef.current === null || definition === "") {
      return
    }

    let cancelled = false
    renderSequenceRef.current += 1
    const currentRenderId = `${renderId}-${renderSequenceRef.current}`

    const renderGraph = async (): Promise<void> => {
      try {
        const { default: mermaid } = await import("mermaid")
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          flowchart: {
            curve: "linear",
            htmlLabels: false,
            useMaxWidth: true,
          },
        })
        const { svg } = await mermaid.render(currentRenderId, definition)
        if (!cancelled && graphRef.current !== null) {
          graphRef.current.innerHTML = svg
        }
        setRenderError(null)
      } catch (error) {
        setRenderError(error instanceof Error ? error.message : "Mermaid 렌더링 실패")
      }
    }

    void renderGraph()
    return () => {
      cancelled = true
    }
  }, [definition, renderId])

  if (workflowGraph === null) {
    return (
      <section className="workspace">
        <div className="panel">sidecar online 이후 LangGraph workflow를 불러옵니다.</div>
      </section>
    )
  }

  return (
    <section className="workspace">
      <div className="panel workflow-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">LangGraph</p>
            <h2>Workflow 실행 그래프</h2>
          </div>
          {queryResult?.traceUrl !== null && queryResult?.traceUrl !== undefined ? (
            <a
              className="secondary-link"
              href={queryResult.traceUrl}
              target="_blank"
              rel="noreferrer"
            >
              <ExternalLink size={16} />
              LangSmith
            </a>
          ) : null}
        </div>
        {renderError === null ? null : <div className="error-panel">{renderError}</div>}
        <div className="graph-stage" data-mermaid-definition={definition} ref={graphRef} />
        <div className="node-run-grid">
          {workflowGraph.nodes.map((node) => {
            const run = queryResult?.nodeRuns.find((candidate) => candidate.nodeId === node.nodeId)
            const isActive = activeNodeId === node.nodeId
            return (
              <article className={isActive ? "node-card active" : "node-card"} key={node.nodeId}>
                <strong>{node.label}</strong>
                <span>{isActive ? "실행 중" : run === undefined ? "대기" : "완료"}</span>
                <p>{node.description}</p>
                {run === undefined ? null : <code>{formatDuration(run.durationMs)}</code>}
              </article>
            )
          })}
        </div>
      </div>
    </section>
  )
}
