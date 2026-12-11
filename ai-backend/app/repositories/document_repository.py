
import hashlib
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import (
    Document,
    DocumentVersion,
    ChunkContent,
    DocumentVersionChunk,
)


def update_processing_status(
    db: Session,
    version_id: UUID,
    status: str,
    error_message: str = None,
):
    version = db.get(DocumentVersion, version_id)

    if version is None:
        return False

    version.processing_status = status
    version.error_message = error_message

    latest_version = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == version.document_id)
        .order_by(DocumentVersion.version_number.desc())
        .first()
    )

    print(f"DEBUG: Latest version ID: {latest_version.id if latest_version else None}")
    print(f"DEBUG: Current version ID: {version.id}")

    if latest_version and latest_version.id == version.id:
        document = db.get(Document, version.document_id)

        if document is not None:
            print(f"DEBUG: Parent status before update: {document.status}")

            if document.status != "DELETED":
                document.status = status

            print(f"DEBUG: Parent status after update: {document.status}")
        else:
            print("DEBUG: Parent document not found")
    else:
        print("DEBUG: Current version is not the latest version")

    db.commit()
    db.refresh(version)

    return True


def delete_document_chunks_without_commit(
    db: Session,
    version_id: UUID,
):
    """
    Delete only the mappings belonging to this version.
    Reusable chunk contents are never deleted here.
    """
    statement = delete(DocumentVersionChunk).where(
        DocumentVersionChunk.document_version_id == version_id
    )

    db.execute(statement)


def save_document_chunks(
    db: Session,
    version_id: UUID,
    chunks: list,
):
    try:
        # Find the document version.
        version = db.get(DocumentVersion, version_id)

        if version is None:
            raise ValueError("Document version not found")

        # Find the tenant that owns this document.
        document = db.get(Document, version.document_id)

        if document is None:
            raise ValueError("Parent document not found")

        tenant_id = document.tenant_id

        # Remove previous mappings for this version.
        delete_document_chunks_without_commit(db, version_id)

        # Process each newly generated chunk.
        for index, chunk in enumerate(chunks):
            content = chunk["content"]

            # Generate SHA-256 hash from the exact chunk content.
            content_hash = hashlib.sha256(
                content.encode("utf-8")
            ).hexdigest()

            # Insert new content only if it doesn't already exist
            # for this tenant.
            statement = (
                insert(ChunkContent)
                .values(
                    tenant_id=tenant_id,
                    content_hash=content_hash,
                    content=content,
                )
                .on_conflict_do_nothing(
                    index_elements=[
                        "tenant_id",
                        "content_hash",
                    ]
                )
                .returning(ChunkContent.id)
            )

            result = db.execute(statement)
            chunk_content_id = result.scalar_one_or_none()

            # If the content already exists, reuse its ID.
            if chunk_content_id is None:
                existing_content = db.execute(
                    select(ChunkContent).where(
                        ChunkContent.tenant_id == tenant_id,
                        ChunkContent.content_hash == content_hash,
                    )
                ).scalar_one()

                # Protect against the extremely unlikely hash collision.
                if existing_content.content != content:
                    raise ValueError(
                        "SHA-256 collision detected for chunk content"
                    )

                chunk_content_id = existing_content.id

            # Connect this version and position to reusable content.
            mapping = DocumentVersionChunk(
                document_version_id=version_id,
                chunk_content_id=chunk_content_id,
                chunk_index=index,
                page_number=chunk["page_number"],
                metadata_=chunk.get("metadata"),
            )

            db.add(mapping)

        # Commit mappings and new content together.
        db.commit()

    except Exception:
        db.rollback()
        raise


def delete_document_chunks(
    db: Session,
    version_id: UUID,
):
    # Delete mappings only. Never delete shared content here.
    statement = delete(DocumentVersionChunk).where(
        DocumentVersionChunk.document_version_id == version_id
    )

    db.execute(statement)
    db.commit()
