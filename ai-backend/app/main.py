
from fastapi import FastAPI

app = FastAPI(
    title="KnowBase AI Backend",
    description="AI and document processing services for KnowBase Enterprise RAG",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "KnowBase AI Backend is running",
        "status": "healthy"
    }


@app.get("/health")
def health_check():
    return {
        "status": "UP"
    }
