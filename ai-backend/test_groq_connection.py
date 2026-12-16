
from app.services.llm.groq_service import generate_chat_completion

messages = [
    {
        "role": "user",
        "content": "Reply with exactly: KnowBase Groq connection successful."
    }
]

try:
    response = generate_chat_completion(
        messages=messages,
        temperature=0,
        max_tokens=512,
    )

    print("Groq response:", response)

except Exception as exc:
    print("Groq connection failed:", type(exc).__name__, str(exc))
