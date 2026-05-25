"""
In-memory vector store using cosine similarity.
Thread-safe for single-process FastAPI with async workers.
"""

from __future__ import annotations
import numpy as np
from typing import List, Tuple, Dict, Any
from app.utils.logger import get_logger

logger = get_logger("vectorstore")


class InMemoryVectorStore:
    def __init__(self):
        self._vectors: List[np.ndarray] = []      # shape (dim,)
        self._metadata: List[Dict[str, Any]] = []
        self._initialized = False

    # ── Insertion ────────────────────────────────────────────────────────────

    def add(self, embedding: List[float], metadata: Dict[str, Any]) -> None:
        vec = np.array(embedding, dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm          # pre-normalise for fast cosine similarity
        self._vectors.append(vec)
        self._metadata.append(metadata)

    def add_batch(self, embeddings: List[List[float]], metadatas: List[Dict[str, Any]]) -> None:
        assert len(embeddings) == len(metadatas)
        for emb, meta in zip(embeddings, metadatas):
            self.add(emb, meta)
        logger.info(f"Vectorstore: indexed {len(embeddings)} chunks (total={len(self._vectors)})")

    # ── Query ────────────────────────────────────────────────────────────────

    def query(self, query_embedding: List[float], top_k: int = 3,
              threshold: float = 0.70) -> List[Tuple[Dict[str, Any], float]]:
        if not self._vectors:
            logger.warning("Vectorstore is empty – no results returned.")
            return []

        q = np.array(query_embedding, dtype=np.float32)
        norm = np.linalg.norm(q)
        if norm > 0:
            q = q / norm

        matrix = np.stack(self._vectors)          # (N, dim)
        scores = matrix @ q                       # cosine similarity (already normalised)

        # Log similarity scores for debugging
        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in top_indices:
            score = float(scores[idx])
            logger.debug(f"  chunk_id={self._metadata[idx].get('chunk_id')} score={score:.4f}")
            if score >= threshold:
                results.append((self._metadata[idx], score))

        logger.info(f"Retrieved {len(results)}/{top_k} chunks above threshold={threshold}")
        return results

    # ── Stats ─────────────────────────────────────────────────────────────────

    @property
    def count(self) -> int:
        return len(self._vectors)

    def clear(self) -> None:
        self._vectors.clear()
        self._metadata.clear()
        logger.info("Vectorstore cleared.")


# Singleton
vector_store = InMemoryVectorStore()
