
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.internal_auth import verify_internal_api_key

from app.schemas.retrieval import (
    HybridRetrievalRequest,
    HybridRetrievalResponse,
)

from app.services.retrieval.hybrid_retrieval_service import (
    retrieve_hybrid_chunks,
)


router = APIRouter(
    prefix="/internal/retrieval",
    tags=["Internal Retrieval"],
)


@router.post(
    "/search",
    response_model=HybridRetrievalResponse,
    status_code=status.HTTP_200_OK,
)
def hybrid_retrieval(
    request: HybridRetrievalRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_internal_api_key),
):
    try:
        results = retrieve_hybrid_chunks(
            db=db,
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            roles=request.roles,
            query=request.query,
            top_k=request.top_k,
            candidate_limit=request.candidate_limit,
            chunk_type=request.chunk_type,
        )

        return HybridRetrievalResponse(
            query=request.query,
            total_results=len(results),
            results=results,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
