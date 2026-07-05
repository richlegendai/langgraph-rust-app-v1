import os

from openai import OpenAI, OpenAIError

from local_codex_rag.errors import OpenAiApiError


def ask_openai_api(
    prompt: str,
    model: str,
    api_key_env: str,
    timeout_seconds: int,
) -> str:
    api_key = os.environ.get(api_key_env)
    if api_key is None or api_key.strip() == "":
        raise OpenAiApiError(
            detail=f"{api_key_env} environment variable is not set",
        )

    client = OpenAI(api_key=api_key, timeout=float(timeout_seconds))
    try:
        response = client.responses.create(
            model=model,
            input=prompt,
        )
    except OpenAIError as exc:
        raise OpenAiApiError(detail=str(exc)) from exc

    answer = response.output_text.strip()
    if answer == "":
        raise OpenAiApiError(detail="response output_text was empty")
    return answer
