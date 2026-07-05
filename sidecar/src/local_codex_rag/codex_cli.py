import shlex
import subprocess
from collections.abc import Sequence

from local_codex_rag.documents import DocumentChunk
from local_codex_rag.errors import CodexCliError

GUARDRAIL = (
    "너는 파일을 수정하지 말고, 아래 문서만 참고해서 답변 텍스트만 출력해.\n"
    "명령 실행, 파일 생성, 파일 수정은 하지 마.\n"
    "근거가 부족하면 모른다고 답해."
)


def build_prompt(question: str, chunks: Sequence[DocumentChunk], max_context_chars: int) -> str:
    context_blocks: list[str] = []
    used_chars = 0

    for chunk in chunks:
        block = f"[{chunk.chunk_id}] {chunk.path}\n{chunk.text}"
        next_size = used_chars + len(block)
        if next_size > max_context_chars:
            break
        context_blocks.append(block)
        used_chars = next_size

    context = "\n\n".join(context_blocks)
    return f"{GUARDRAIL}\n\n문서 context:\n{context}\n\n질문:\n{question}\n\n답변:"


def ask_codex(command_template: str, prompt: str, timeout_seconds: int) -> str:
    command = shlex.split(command_template)
    if not command:
        raise CodexCliError(return_code=127, stderr="Codex command is empty", stdout="")

    try:
        if command[-1] == "-":
            result = subprocess.run(
                command,
                input=prompt,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        else:
            result = subprocess.run(
                [*command, prompt],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else "process timed out"
        raise CodexCliError(return_code=None, stderr=stderr, stdout=stdout) from exc
    except OSError as exc:
        raise CodexCliError(return_code=127, stderr=str(exc), stdout="") from exc

    if result.returncode != 0:
        raise CodexCliError(
            return_code=result.returncode,
            stderr=result.stderr.strip(),
            stdout=result.stdout.strip(),
        )

    return result.stdout.strip()
