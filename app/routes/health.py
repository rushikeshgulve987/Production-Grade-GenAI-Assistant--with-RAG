from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.vectorstore.store import vector_store
from app.config import settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        vectorstore_docs=vector_store.count,
        llm_provider=settings.llm_provider,
        embedding_provider=settings.embedding_provider,
    )
