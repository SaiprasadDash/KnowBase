
from fastapi import APIRouter, BackgroundTasks, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.storage import validate_storage_path
from app.schemas.processing import (
    DocumentProcessingRequest,
    DocumentProcessingResponse,
)
from app.services.document_processor import process_and_save_document
from app.repositories.document_repository import update_processing_status
from app.models import DocumentVersion

router = APIRouter(
    prefix="/internal/documents",
    tags=["Document Processing"],
)


def process_document_task(request: DocumentProcessingRequest):
    db: Session = SessionLocal()

    try:
        # Step 1: Mark document as PROCESSING.
        update_processing_status(
            db,
            request.version_id,
            "PROCESSING",
        )

        # Step 2: Validate the document storage path.
        file_path = validate_storage_path(request.storage_path)

        # Step 3: Extract, clean, chunk and save.
        result = process_and_save_document(
            db=db,
            version_id=request.version_id,
            file_path=str(file_path),
        )

        # Step 4: Update page count and completion status.
        version = db.get(DocumentVersion, request.version_id)

        if version is None:
            raise ValueError("Document version not found")

        version.page_count = result["page_count"]
        db.commit()

        update_processing_status(
            db,
            request.version_id,
            "COMPLETED",
        )

        print(
            f"Document processed successfully: "
            f"{request.document_id}, "
            f"chunks: {result['total_chunks']}"
        )

    except Exception as error:
        db.rollback()

        update_processing_status(
            db,
            request.version_id,
            "FAILED",
            str(error),
        )

        print(f"Document processing failed: {error}")

    finally:
        db.close()


@router.post(
    "/process",
    response_model=DocumentProcessingResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def process_document(
    request: DocumentProcessingRequest,
    background_tasks: BackgroundTasks,
):
    background_tasks.add_task(process_document_task, request)

    return DocumentProcessingResponse(
        message="Document processing job accepted",
        document_id=request.document_id,
        version_id=request.version_id,
        status="PENDING",
    )
