
import re


def clean_text(text: str) -> str:
    if not text:
        return ""

    # Normalize multiple spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove unnecessary blank lines
    text = re.sub(r"\n\s*\n+", "\n", text)

    return text.strip()


def clean_table(table: list) -> list:
    cleaned_table = []

    for row in table:
        cleaned_row = []

        for cell in row:
            if cell is None:
                cleaned_cell = ""
            else:
                cleaned_cell = clean_text(
                    str(cell).replace("\n", " ").replace("\r", " ")
                )

            cleaned_row.append(cleaned_cell)

        cleaned_table.append(cleaned_row)

    return cleaned_table
