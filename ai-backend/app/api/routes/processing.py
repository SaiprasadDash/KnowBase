
from fastapi import APIRouter, BackgroundTasks, status

from app.schemas.processing import (
    DocumentProcessingRequest,
    DocumentProcessingResponse,
)

router = APIRouter(
    prefix="/internal/documents",
    tags=["Document Processing"],
)


def process_document_task(request: DocumentProcessingRequest):
    # Actual extraction and processing will be implemented next.
    print(
        f"Processing document: {request.document_id}, "
        f"version: {request.version_id}"
    )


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
