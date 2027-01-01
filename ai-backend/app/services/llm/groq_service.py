
from functools import lru_cache
from typing import Any

from groq import Groq

from app.core.config import settings


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    """
    Create and reuse a Groq client.
    """
    return Groq(api_key=settings.GROQ_API_KEY)


def generate_chat_completion(
    messages: list[dict[str, str]],
    temperature: float = 0.2,
    max_tokens: int = 1024,
    reasoning_effort: str | None = None,
) -> dict[str, Any]:
    """
    Generate a response using Groq and return
    the answer along with actual usage metadata.
    """

    client = get_groq_client()

    extra = {"reasoning_effort": reasoning_effort} if reasoning_effort else {}

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        **extra,
    )

    choice = response.choices[0]
    content = choice.message.content

    if not content:
        raise RuntimeError(
            f"Groq returned an empty response. "
            f"Finish reason: {choice.finish_reason}"
        )

    usage = response.usage

    return {
        "content": content,
        "model_name": response.model,
        "prompt_tokens": usage.prompt_tokens if usage else None,
        "completion_tokens": usage.completion_tokens if usage else None,
    }
