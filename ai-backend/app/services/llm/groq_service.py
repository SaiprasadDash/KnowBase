
from functools import lru_cache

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
) -> str:
    """
    Generate a response using the configured Groq model.
    """

    client = get_groq_client()

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError(
            f"Groq returned an empty response. "
            f"Finish reason: {response.choices[0].finish_reason}"
        )

    return content
