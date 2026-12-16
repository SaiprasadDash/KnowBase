
from app.services.extraction.pdf_extractor import extract_pdf_text
from app.services.cleaning.text_cleaner import clean_text, clean_table
from app.services.chunking.text_chunker import chunk_text
from app.repositories.document_repository import save_document_chunks
from sqlalchemy.orm import Session
from pathlib import Path
from uuid import UUID

import hashlib


def prepare_document(file_path: str):
    # Step 1: Extract based on file extension
    file_extension = Path(file_path).suffix.lower()

    if file_extension == ".pdf":
        pages = extract_pdf_text(file_path)

    elif file_extension == ".txt":
        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            errors="replace",
        ) as file:
            text = file.read()

        pages = [{
            "page_number": 1,
            "content": text,
            "tables": [],
        }]

    else:
        raise ValueError(
            f"Unsupported document format: {file_extension}"
        )

    cleaned_pages = []

    # Step 2: Clean text and tables separately
    for page in pages:
        cleaned_tables = []

        for table in page["tables"]:
            cleaned_tables.append(clean_table(table))

        cleaned_pages.append({
            "page_number": page["page_number"],
            "content": clean_text(page["content"]),
            "tables": cleaned_tables,
        })

    # Step 3: Return structured page data
    return {
        "page_count": len(pages),
        "pages": cleaned_pages,
    }



def process_and_save_document(
    db: Session,
    version_id: UUID,
    file_path: str,
):
    # Step 1: Extract and clean document
    result = prepare_document(file_path)

    # Step 2: Combine page text and tables for chunking
    chunk_pages = []

    for page in result["pages"]:

        table_text = ""

        for table_index, table in enumerate(page["tables"], start=1):

            table_text += f"\n[Table {table_index}]\n"

            for row in table:
                table_text += " | ".join(row) + "\n"

        chunk_pages.append({
            "page_number": page["page_number"],
            "content": page["content"] + "\n" + table_text
        })

    # Step 3: Generate chunks
    chunks = chunk_text(chunk_pages)

    # Step 4: Save chunks
    save_document_chunks(
        db=db,
        version_id=version_id,
        chunks=chunks,
    )

    return {
        "page_count": result["page_count"],
        "total_chunks": len(chunks),
    }


def calculate_file_hash(file_path: str) -> str:
    """
    Calculate SHA-256 hash of the complete file.
    Reads in chunks to avoid loading large files into memory.
    """
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(block)

    return sha256.hexdigest()
