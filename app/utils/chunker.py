from typing import List
import re


def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
    """
    Splits text into overlapping chunks by word count.
    Falls back gracefully for very short texts.
    """
    words = text.split()
    if len(words) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap

    return chunks


def count_tokens_approx(text: str) -> int:
    """Rough token count (1 token ≈ 4 chars)."""
    return max(1, len(text) // 4)
