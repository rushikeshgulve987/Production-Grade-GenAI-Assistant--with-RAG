"""
RAG pipeline: embed query → similarity search → build context → call LLM.
"""

from __future__ import annotations
from typing import List, Tuple, Dict, Any
from app.services.embedding_service import embed_query
from app.services.llm_service import generate_response
from app.services.memory_service import get_history, add_turn
from app.vectorstore.store import vector_store
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("rag")

FALLBACK_RESPONSE = (
    "I could not find enough information in the knowledge base to answer this question. "
    "Please rephrase your query or contact support@trueailab.com for assistance."
)


async def rag_query(session_id: str, user_message: str) -> Dict[str, Any]:
    """
    Full RAG pipeline:
    1. Embed the user query
    2. Similarity search against vector store
    3. Apply similarity threshold (fallback if below)
    4. Build context string
    5. Inject context + history into LLM prompt
    6. Store turn in memory
    7. Return structured response
    """

    # ── Step 1: Embed query ───────────────────────────────────────────────────
    logger.info(f"[RAG] Session={session_id} | Query: {user_message[:80]}...")
    query_embedding = await embed_query(user_message)

    # ── Step 2 & 3: Retrieve top-K chunks above threshold ───────────────────
    results: List[Tuple[Dict, float]] = vector_store.query(
        query_embedding,
        top_k=settings.top_k,
        threshold=settings.similarity_threshold,
    )

    # ── Step 4: Build context (or fallback) ──────────────────────────────────
    retrieved_chunks = []
    if not results:
        logger.warning(f"[RAG] No chunks above threshold={settings.similarity_threshold}. Using fallback.")
        context = ""
    else:
        context_parts = []
        for meta, score in results:
            context_parts.append(
                f"[Source: {meta['title']}]\n{meta['content']}"
            )
            retrieved_chunks.append({
                "title": meta["title"],
                "chunk_id": meta["chunk_id"],
                "score": round(score, 4),
                "preview": meta["content"][:120] + "...",
            })
        context = "\n\n---\n\n".join(context_parts)
        logger.info(f"[RAG] Context built from {len(results)} chunks")

    # ── Step 5: Load conversation history ────────────────────────────────────
    history = get_history(session_id)

    # ── Step 5b: Handle below-threshold without calling LLM ─────────────────
    if not context:
        reply = FALLBACK_RESPONSE
        tokens_used = 0
    else:
        # ── Step 6: Call LLM ─────────────────────────────────────────────────
        reply, tokens_used = await generate_response(context, history, user_message)

    # ── Step 7: Persist turn ─────────────────────────────────────────────────
    add_turn(session_id, user_message, reply)

    return {
        "reply": reply,
        "tokensUsed": tokens_used,
        "retrievedChunks": len(retrieved_chunks),
        "chunks": retrieved_chunks,
        "sessionId": session_id,
    }
