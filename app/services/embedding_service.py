"""
Embedding service.
Supports: OpenAI text-embedding-3-small | Gemini text-embedding-004
Falls back to a deterministic local embedding for demo/testing when no key is set.
"""

from __future__ import annotations
import hashlib
import math
import httpx
from typing import List
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("embedding")

EMBEDDING_DIM = 1536   # matches OpenAI small; Gemini returns 768 (padded below)


# ── Local fallback (no API key required) ────────────────────────────────────

def _local_embed(text: str, dim: int = EMBEDDING_DIM) -> List[float]:
    """
    Deterministic pseudo-embedding for offline/demo use.
    NOT suitable for production – replace with a real API.
    """
    seed = int(hashlib.sha256(text.lower().encode()).hexdigest(), 16)
    vec: List[float] = []
    for i in range(dim):
        # Deterministic but varies by word content
        val = math.sin(seed * (i + 1) * 0.0001) + math.cos(seed * (i + 2) * 0.00013)
        vec.append(val)
    # Word-level overlap boost
    words = set(text.lower().split())
    for i, w in enumerate(words):
        h = int(hashlib.md5(w.encode()).hexdigest(), 16) % dim
        vec[h] += 0.5
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


# ── OpenAI embeddings ────────────────────────────────────────────────────────

async def _openai_embed(texts: List[str]) -> List[List[float]]:
    url = "https://api.openai.com/v1/embeddings"
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {"model": "text-embedding-3-small", "input": texts}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    data = r.json()
    return [item["embedding"] for item in data["data"]]


# ── Gemini embeddings ────────────────────────────────────────────────────────

async def _gemini_embed(texts: List[str]) -> List[List[float]]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"text-embedding-004:batchEmbedContents?key={settings.gemini_api_key}"
    )
    requests_payload = [{"model": "models/text-embedding-004", "content": {"parts": [{"text": t}]}} for t in texts]
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json={"requests": requests_payload})
        r.raise_for_status()
    embeddings = [item["values"] for item in r.json()["embeddings"]]
    # Pad/truncate to EMBEDDING_DIM
    result = []
    for emb in embeddings:
        if len(emb) < EMBEDDING_DIM:
            emb = emb + [0.0] * (EMBEDDING_DIM - len(emb))
        else:
            emb = emb[:EMBEDDING_DIM]
        result.append(emb)
    return result


# ── Public interface ─────────────────────────────────────────────────────────

async def embed_texts(texts: List[str]) -> List[List[float]]:
    provider = settings.embedding_provider
    try:
        if provider == "openai" and settings.openai_api_key:
            logger.info(f"Embedding {len(texts)} text(s) via OpenAI")
            return await _openai_embed(texts)
        elif provider == "gemini" and settings.gemini_api_key:
            logger.info(f"Embedding {len(texts)} text(s) via Gemini")
            return await _gemini_embed(texts)
        else:
            logger.warning("No embedding API key found – using local fallback embeddings.")
            return [_local_embed(t) for t in texts]
    except httpx.HTTPStatusError as e:
        logger.error(f"Embedding API error {e.response.status_code}: {e.response.text}")
        logger.warning("Falling back to local embeddings.")
        return [_local_embed(t) for t in texts]
    except Exception as e:
        logger.error(f"Embedding error: {e}")
        logger.warning("Falling back to local embeddings.")
        return [_local_embed(t) for t in texts]


async def embed_query(text: str) -> List[float]:
    results = await embed_texts([text])
    return results[0]
