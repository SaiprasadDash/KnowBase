from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes.processing import router as processing_router
from app.api.routes.retrieval import router as retrieval_router
from app.core.database import get_db

from app.services.retrieval.reranker_service import get_reranker
from app.services.embedding.embedding_service import generate_query_embedding

from app.api.routes.answer import router as answer_router

generate_query_embedding("warm up")
list(get_reranker().rerank(query="warm up", documents=["warm up"]))

import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="KnowBase AI Backend",
    description="AI and document processing services for KnowBase Enterprise RAG",
    version="1.0.0"
)

app.include_router(processing_router)
app.include_router(retrieval_router)
app.include_router(answer_router)


@app.get("/")
def root():
    return {
        "message": "KnowBase AI Backend is running",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {"status": "UP"}


@app.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "database": "enterprise_rag",
        "status": "connected"
    }