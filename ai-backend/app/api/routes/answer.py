
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.internal_auth import verify_internal_api_key

from app.schemas.answer import (
    AnswerGenerationRequest,
    AnswerGenerationResponse,
)

from app.services.llm.answer_generation_service import (
    generate_rag_answer,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/internal/answer",
    tags=["Answer Generation"],
)


@router.post(
    "/generate",
    response_model=AnswerGenerationResponse,
    status_code=status.HTTP_200_OK,
)
def generate_answer(
    request: AnswerGenerationRequest,
    db: Session = Depends(get_db),
    authenticated: bool = Depends(verify_internal_api_key),
):
    try:
        result = generate_rag_answer(
            db=db,
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            roles=request.roles,
            query=request.query,
            top_k=request.top_k,
            candidate_limit=request.candidate_limit,
            chunk_type=request.chunk_type,
            conversation_history=[
                message.model_dump()
                for message in request.conversation_history
            ],
        )

        return AnswerGenerationResponse(**result)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Answer generation failed")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Answer generation failed.",
        ) from exc
