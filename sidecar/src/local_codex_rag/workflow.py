from dataclasses import dataclass
from time import perf_counter
from typing import TypedDict, assert_never

from local_codex_rag.codex_cli import ask_codex, build_prompt
from local_codex_rag.documents import DocumentChunk
from local_codex_rag.errors import DependencyUnavailableError
from local_codex_rag.openai_api import ask_openai_api
from local_codex_rag.settings import AnswerBackend
from local_codex_rag.vector_store import VectorStore

NO_CONTEXT_ANSWER = "인덱싱된 문서 context가 없습니다. 문서를 먼저 인덱싱한 뒤 다시 질문해 주세요."
WORKFLOW_NODE_IDS = ("retrieve_context", "build_prompt", "call_codex_cli")


@dataclass(frozen=True, slots=True)
class WorkflowGraphNode:
    node_id: str
    label: str
    description: str


@dataclass(frozen=True, slots=True)
class WorkflowGraphEdge:
    source: str
    target: str


@dataclass(frozen=True, slots=True)
class WorkflowNodeRun:
    node_id: str
    label: str
    duration_ms: float
    status: str = "completed"


class RagState(TypedDict):
    question: str
    collection: str
    top_k: int
    retrieved_chunks: tuple[DocumentChunk, ...]
    prompt: str
    answer: str
    node_runs: tuple[WorkflowNodeRun, ...]


class RetrieveContextUpdate(TypedDict):
    retrieved_chunks: tuple[DocumentChunk, ...]
    node_runs: tuple[WorkflowNodeRun, ...]


class BuildPromptUpdate(TypedDict):
    prompt: str
    node_runs: tuple[WorkflowNodeRun, ...]


class GenerateAnswerUpdate(TypedDict):
    answer: str
    node_runs: tuple[WorkflowNodeRun, ...]


@dataclass(frozen=True, slots=True)
class RagWorkflowConfig:
    codex_command: str
    answer_backend: AnswerBackend
    openai_model: str
    openai_api_key_env: str
    timeout_seconds: int
    max_context_chars: int
    backend: str


def run_rag_workflow(
    store: VectorStore,
    config: RagWorkflowConfig,
    question: str,
    collection: str,
    top_k: int,
) -> RagState:
    if config.backend == "langgraph":
        return _run_langgraph(store, config, question, collection, top_k)
    return _run_sequential(store, config, question, collection, top_k)


def get_workflow_graph() -> tuple[
    tuple[WorkflowGraphNode, ...],
    tuple[WorkflowGraphEdge, ...],
    str,
]:
    nodes = (
        WorkflowGraphNode(
            node_id="retrieve_context",
            label="Retrieve context",
            description="문서 vector store에서 질문과 가까운 chunk를 검색합니다.",
        ),
        WorkflowGraphNode(
            node_id="build_prompt",
            label="Build prompt",
            description="검색된 chunk와 질문을 Codex 또는 OpenAI용 RAG prompt로 조립합니다.",
        ),
        WorkflowGraphNode(
            node_id="call_codex_cli",
            label="Generate answer",
            description="설정된 답변 backend로 최종 답변을 생성합니다.",
        ),
    )
    edges = (
        WorkflowGraphEdge(source="retrieve_context", target="build_prompt"),
        WorkflowGraphEdge(source="build_prompt", target="call_codex_cli"),
    )
    mermaid = """graph LR
  retrieve_context[Retrieve context]
  build_prompt[Build prompt]
  call_codex_cli[Generate answer]
  retrieve_context --> build_prompt
  build_prompt --> call_codex_cli"""
    return nodes, edges, mermaid


def _run_sequential(
    store: VectorStore,
    config: RagWorkflowConfig,
    question: str,
    collection: str,
    top_k: int,
) -> RagState:
    retrieve_started = perf_counter()
    hits = store.search(collection=collection, question=question, top_k=top_k)
    chunks = tuple(hit.chunk for hit in hits)
    node_runs = (_node_run("retrieve_context", "Retrieve context", retrieve_started),)
    prompt_started = perf_counter()
    prompt = build_prompt(
        question=question,
        chunks=chunks,
        max_context_chars=config.max_context_chars,
    )
    node_runs = (*node_runs, _node_run("build_prompt", "Build prompt", prompt_started))
    answer_started = perf_counter()
    if not chunks:
        return {
            "question": question,
            "collection": collection,
            "top_k": top_k,
            "retrieved_chunks": chunks,
            "prompt": prompt,
            "answer": NO_CONTEXT_ANSWER,
            "node_runs": (
                *node_runs,
                _node_run("call_codex_cli", "Generate answer", answer_started),
            ),
        }
    answer = answer_question(prompt=prompt, config=config)
    return {
        "question": question,
        "collection": collection,
        "top_k": top_k,
        "retrieved_chunks": chunks,
        "prompt": prompt,
        "answer": answer,
        "node_runs": (*node_runs, _node_run("call_codex_cli", "Generate answer", answer_started)),
    }


def _node_run(node_id: str, label: str, started_at: float) -> WorkflowNodeRun:
    return WorkflowNodeRun(
        node_id=node_id,
        label=label,
        duration_ms=round((perf_counter() - started_at) * 1000, 2),
    )


def answer_question(prompt: str, config: RagWorkflowConfig) -> str:
    match config.answer_backend:
        case "codex_cli":
            return ask_codex(
                command_template=config.codex_command,
                prompt=prompt,
                timeout_seconds=config.timeout_seconds,
            )
        case "openai_api":
            return ask_openai_api(
                prompt=prompt,
                model=config.openai_model,
                api_key_env=config.openai_api_key_env,
                timeout_seconds=config.timeout_seconds,
            )
        case unreachable:
            assert_never(unreachable)


def _run_langgraph(
    store: VectorStore,
    config: RagWorkflowConfig,
    question: str,
    collection: str,
    top_k: int,
) -> RagState:
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise DependencyUnavailableError(
            package="langgraph",
            detail=(
                "install with `uv sync --extra rag` or set "
                "LOCAL_CODEX_RAG_WORKFLOW_BACKEND=sequential"
            ),
        ) from exc

    def retrieve_context(state: RagState) -> RetrieveContextUpdate:
        started_at = perf_counter()
        hits = store.search(
            collection=state["collection"],
            question=state["question"],
            top_k=state["top_k"],
        )
        return {
            "retrieved_chunks": tuple(hit.chunk for hit in hits),
            "node_runs": (
                *state["node_runs"],
                _node_run("retrieve_context", "Retrieve context", started_at),
            ),
        }

    def build_context_prompt(state: RagState) -> BuildPromptUpdate:
        started_at = perf_counter()
        return {
            "prompt": build_prompt(
                question=state["question"],
                chunks=state["retrieved_chunks"],
                max_context_chars=config.max_context_chars,
            ),
            "node_runs": (
                *state["node_runs"],
                _node_run("build_prompt", "Build prompt", started_at),
            ),
        }

    def call_codex_cli(state: RagState) -> GenerateAnswerUpdate:
        started_at = perf_counter()
        if not state["retrieved_chunks"]:
            return {
                "answer": NO_CONTEXT_ANSWER,
                "node_runs": (
                    *state["node_runs"],
                    _node_run("call_codex_cli", "Generate answer", started_at),
                ),
            }
        return {
            "answer": answer_question(prompt=state["prompt"], config=config),
            "node_runs": (
                *state["node_runs"],
                _node_run("call_codex_cli", "Generate answer", started_at),
            ),
        }

    graph = StateGraph(RagState)
    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("build_prompt", build_context_prompt)
    graph.add_node("call_codex_cli", call_codex_cli)
    graph.add_edge(START, "retrieve_context")
    graph.add_edge("retrieve_context", "build_prompt")
    graph.add_edge("build_prompt", "call_codex_cli")
    graph.add_edge("call_codex_cli", END)
    app = graph.compile()
    result = app.invoke(
        {
            "question": question,
            "collection": collection,
            "top_k": top_k,
            "retrieved_chunks": (),
            "prompt": "",
            "answer": "",
            "node_runs": (),
        }
    )
    return {
        "question": str(result["question"]),
        "collection": str(result["collection"]),
        "top_k": int(result["top_k"]),
        "retrieved_chunks": tuple(result["retrieved_chunks"]),
        "prompt": str(result["prompt"]),
        "answer": str(result["answer"]),
        "node_runs": tuple(result["node_runs"]),
    }
