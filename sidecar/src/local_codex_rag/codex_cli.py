import shlex
import subprocess
from collections.abc import Sequence
from typing import Final

from local_codex_rag.documents import DocumentChunk
from local_codex_rag.errors import CodexCliError

GUARDRAIL = (
    "너는 파일을 수정하지 말고, 아래 문서만 참고해서 답변 텍스트만 출력해.\n"
    "명령 실행, 파일 생성, 파일 수정은 하지 마.\n"
    "후속 질문 목록, Q1-Q10, 복권 문구, 세션 요약, 커밋 메시지는 출력하지 마.\n"
    "근거가 부족하면 모른다고 답해."
)

LOTTERY_TEMPLATE_LINE: Final = "나 주현은 이번주 로또 1등, 연금복권 1등에 당첨됩니다."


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


def strip_response_template_noise(answer: str) -> str:
    lines = answer.strip().splitlines()
    cutoff = len(lines)

    for index, line in enumerate(lines):
        if line.strip().startswith("Q1.") and all(
            any(candidate.strip().startswith(f"Q{number}.") for candidate in lines[index:])
            for number in range(1, 11)
        ):
            cutoff = index
            break

    content_lines = [line for line in lines[:cutoff] if line.strip() != LOTTERY_TEMPLATE_LINE]
    return "\n".join(content_lines).strip()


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

    return strip_response_template_noise(result.stdout)
