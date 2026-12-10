
import re


def _chunk_plain_text(text: str, chunk_size: int, overlap: int):
    chunks = []

    start = 0

    while start < len(text):
        end = start + chunk_size

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def _chunk_table(table_text: str, chunk_size: int):
    lines = [
        line.strip()
        for line in table_text.splitlines()
        if line.strip()
    ]

    if not lines:
        return []

    header = lines[0]
    rows = lines[1:]

    chunks = []
    current_chunk = header

    for row in rows:

        candidate = current_chunk + "\n" + row

        if len(candidate) <= chunk_size:
            current_chunk = candidate

        else:
            chunks.append(current_chunk)

            # Repeat the table header in the next chunk
            current_chunk = header + "\n" + row

            # Handle a single row larger than chunk_size
            if len(current_chunk) > chunk_size:
                row_chunks = _chunk_plain_text(
                    row,
                    chunk_size - len(header) - 1,
                    0
                )

                for row_chunk in row_chunks:
                    chunks.append(header + "\n" + row_chunk)

                current_chunk = header

    if current_chunk != header:
        chunks.append(current_chunk)

    return chunks


def chunk_text(
    pages: list,
    chunk_size: int = 1000,
    overlap: int = 150,
):
    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []

    for page in pages:

        text = page["content"]
        page_number = page["page_number"]

        # Separate table sections from ordinary text
        sections = re.split(
            r"(\[Table \d+\])",
            text
        )

        index = 0

        while index < len(sections):

            section = sections[index].strip()

            if re.fullmatch(r"\[Table \d+\]", section):

                table_text = (
                    sections[index + 1]
                    if index + 1 < len(sections)
                    else ""
                )

                table_chunks = _chunk_table(
                    table_text,
                    chunk_size
                )

                for table_chunk in table_chunks:
                    chunks.append({
                        "content": section + "\n" + table_chunk,
                        "page_number": page_number
                    })

                index += 2

            else:

                plain_chunks = _chunk_plain_text(
                    section,
                    chunk_size,
                    overlap
                )

                for plain_chunk in plain_chunks:
                    chunks.append({
                        "content": plain_chunk,
                        "page_number": page_number
                    })

                index += 1

    return chunks
