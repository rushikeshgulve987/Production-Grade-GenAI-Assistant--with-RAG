from fastapi import APIRouter, HTTPException, status
from app.models.schemas import ChatRequest, ChatResponse, ErrorResponse, RetrievedChunk
from app.services.rag_service import rag_query
from app.services.memory_service import clear_session, get_history
from app.utils.logger import get_logger
from datetime import datetime

logger = get_logger("routes.chat")
router = APIRouter(prefix="/api", tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def chat(req: ChatRequest):
    """Main chat endpoint with RAG pipeline."""
    try:
        result = await rag_query(req.sessionId, req.message)
        return ChatResponse(
            reply=result["reply"],
            tokensUsed=result["tokensUsed"],
            retrievedChunks=result["retrievedChunks"],
            chunks=[RetrievedChunk(**c) for c in result["chunks"]],
            sessionId=result["sessionId"],
        )
    except ValueError as e:
        logger.error(f"Chat ValueError: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal error occurred. Please try again.",
        )


@router.delete("/session/{session_id}", tags=["chat"])
async def clear_conversation(session_id: str):
    """Clear conversation history for a session."""
    clear_session(session_id)
    return {"message": f"Session {session_id} cleared.", "sessionId": session_id}


@router.get("/session/{session_id}/history", tags=["chat"])
async def get_session_history(session_id: str):
    """Get conversation history for a session."""
    history = get_history(session_id)
    return {"sessionId": session_id, "history": history, "count": len(history)}
