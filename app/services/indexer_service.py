"""
Loads docs.json, chunks documents, generates embeddings, and indexes into vectorstore.
"""

from __future__ import annotations
import json
import os
from typing import List, Dict
from app.services.embedding_service import embed_texts
from app.vectorstore.store import vector_store
from app.utils.chunker import chunk_text
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("indexer")


async def index_documents(docs_path: str = "docs.json") -> int:
    """
    Reads docs.json, chunks each document, embeds chunks, stores in vectorstore.
    Returns total number of chunks indexed.
    """
    if not os.path.exists(docs_path):
        logger.error(f"docs.json not found at: {docs_path}")
        return 0

    with open(docs_path, "r", encoding="utf-8") as f:
        documents: List[Dict] = json.load(f)

    all_texts: List[str] = []
    all_metadata: List[Dict] = []
    chunk_counter = 0

    for doc in documents:
        title = doc.get("title", "Untitled")
        content = doc.get("content", "")
        chunks = chunk_text(content, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
        logger.info(f"Document '{title}': {len(chunks)} chunk(s)")

        for i, chunk in enumerate(chunks):
            chunk_id = f"{title.lower().replace(' ', '_')}_{i}"
            all_texts.append(chunk)
            all_metadata.append({
                "title": title,
                "chunk_id": chunk_id,
                "source_doc": title,
                "content": chunk,
                "chunk_index": i,
            })
            chunk_counter += 1

    # Embed in a single batched call
    logger.info(f"Embedding {chunk_counter} chunks...")
    embeddings = await embed_texts(all_texts)

    vector_store.add_batch(embeddings, all_metadata)
    logger.info(f"Indexing complete. Total chunks in store: {vector_store.count}")
    return chunk_counter
