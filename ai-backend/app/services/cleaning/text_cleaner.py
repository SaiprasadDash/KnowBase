import re


def clean_text(text: str) -> str:

    # Replace multiple spaces and tabs with a single space
    text = re.sub(r"[ \t]+", " ", text)

    # Remove unnecessary blank lines
    text = re.sub(r"\n\s*\n+", "\n", text)

    # Remove spaces at the beginning and end
    text = text.strip()

    return text