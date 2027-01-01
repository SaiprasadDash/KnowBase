
import re
import textwrap


def _chunk_plain_text(text: str, chunk_size: int, overlap: int):
    # Matches numbered headings such as "8. Information Security & Data Privacy"
    heading_pattern = r"\d{1,2}\. [A-Z][^:.]{3,80}"

    lines = []
    for line in text.splitlines():
        lines.extend(textwrap.wrap(line.strip(), chunk_size // 2))

    chunks, current, heading = [], [], ""

    for line in lines:
        is_heading = re.fullmatch(heading_pattern, line)
        too_big = len("\n".join(current + [line])) > chunk_size

        if current and (is_heading or too_big):
            chunks.append("\n".join(current))
            tail = []

            # Overlap whole lines, only inside the same section.
            if not is_heading:
                for previous in reversed(current):
                    if len("\n".join([previous] + tail)) > overlap:
                        break
                    tail.insert(0, previous)

                if heading and heading not in tail:
                    tail.insert(0, heading)

            current = tail

        if is_heading:
            heading = line

        current.append(line)

    if current:
        chunks.append("\n".join(current))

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

    # Reserve space for the header and newline.
    available_size = chunk_size - len(header) - 1

    if available_size <= 0:
        raise ValueError(
            "Table header is too large for the configured chunk size"
        )

    chunks = []
    current_chunk = header

    for row in rows:

        candidate = current_chunk + "\n" + row

        if len(candidate) <= chunk_size:
            current_chunk = candidate

        else:
            if current_chunk != header:
                chunks.append(current_chunk)

            # Split oversized rows while preserving the table header.
            if len(row) > available_size:
                row_chunks = _chunk_plain_text(
                    row,
                    available_size,
                    0
                )

                for row_chunk in row_chunks:
                    chunks.append(header + "\n" + row_chunk)

                current_chunk = header

            else:
                current_chunk = header + "\n" + row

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
                        "page_number": page_number,
                        "metadata": {
                            "chunk_type": "TABLE"
                        }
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
                        "page_number": page_number,
                        "metadata": {
                            "chunk_type": "TEXT"
                        }
                    })

                index += 1

    return chunks
