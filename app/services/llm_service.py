"""
LLM service.
Supports: OpenAI GPT-4o | Anthropic Claude | Google Gemini | Mistral
Falls back to a canned response if no API key is configured (demo mode).
"""

from __future__ import annotations
import httpx
import json
from typing import List, Tuple
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("llm")

TEMPERATURE = 0.2
MAX_TOKENS = 1024
TIMEOUT = 45


def _build_prompt(context: str, history: str, question: str) -> str:
    return f"""You are a helpful, precise assistant for TrueAI Lab.

Use ONLY the provided context to answer the user's question. 
If the context does not contain enough information, say so clearly.
Be concise, accurate, and professional.

Context:
{context}

Conversation History:
{history if history else "(No prior conversation)"}

User Question: {question}

Answer:"""


# ── OpenAI ───────────────────────────────────────────────────────────────────

async def _call_openai(prompt: str) -> Tuple[str, int]:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "gpt-4o",
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    data = r.json()
    reply = data["choices"][0]["message"]["content"].strip()
    tokens = data.get("usage", {}).get("total_tokens", 0)
    logger.info(f"OpenAI tokens used: {tokens}")
    return reply, tokens


# ── Claude ───────────────────────────────────────────────────────────────────

async def _call_claude(prompt: str) -> Tuple[str, int]:
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": settings.claude_api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    data = r.json()
    reply = data["content"][0]["text"].strip()
    usage = data.get("usage", {})
    tokens = usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
    logger.info(f"Claude tokens used: {tokens}")
    return reply, tokens


# ── Gemini ───────────────────────────────────────────────────────────────────

async def _call_gemini(prompt: str) -> Tuple[str, int]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-1.5-pro:generateContent?key={settings.gemini_api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": TEMPERATURE, "maxOutputTokens": MAX_TOKENS},
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
    data = r.json()
    reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    tokens = data.get("usageMetadata", {}).get("totalTokenCount", 0)
    logger.info(f"Gemini tokens used: {tokens}")
    return reply, tokens


# ── Mistral ──────────────────────────────────────────────────────────────────

async def _call_mistral(prompt: str) -> Tuple[str, int]:
    url = "https://api.mistral.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.mistral_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "mistral-large-latest",
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    data = r.json()
    reply = data["choices"][0]["message"]["content"].strip()
    tokens = data.get("usage", {}).get("total_tokens", 0)
    logger.info(f"Mistral tokens used: {tokens}")
    return reply, tokens


# ── Demo fallback ─────────────────────────────────────────────────────────────

def _demo_response(context: str, question: str) -> Tuple[str, int]:
    if context.strip():
        preview = context[:500].strip()
        reply = (
            f"[DEMO MODE – No LLM API key configured]\n\n"
            f"Based on the retrieved context, here is relevant information:\n\n{preview}..."
        )
    else:
        reply = (
            "I could not find enough information in the knowledge base to answer this question."
        )
    return reply, 0


# ── Public interface ──────────────────────────────────────────────────────────

async def generate_response(
    context: str,
    history: List[dict],
    question: str,
) -> Tuple[str, int]:
    history_str = "\n".join(
        f"User: {pair['user']}\nAssistant: {pair['assistant']}"
        for pair in history
    )
    prompt = _build_prompt(context, history_str, question)

    provider = settings.llm_provider
    try:
        if provider == "openai" and settings.openai_api_key:
            return await _call_openai(prompt)
        elif provider == "claude" and settings.claude_api_key:
            return await _call_claude(prompt)
        elif provider == "gemini" and settings.gemini_api_key:
            return await _call_gemini(prompt)
        elif provider == "mistral" and settings.mistral_api_key:
            return await _call_mistral(prompt)
        else:
            logger.warning("No LLM API key configured – using demo mode.")
            return _demo_response(context, question)
    except httpx.HTTPStatusError as e:
        status = e.response.status_code
        if status == 401:
            raise ValueError("Invalid or missing API key.")
        elif status == 429:
            raise ValueError("Rate limit exceeded. Please wait and retry.")
        elif status == 400:
            raise ValueError(f"Bad request to LLM API: {e.response.text}")
        else:
            raise ValueError(f"LLM API error {status}: {e.response.text}")
    except httpx.TimeoutException:
        raise ValueError("LLM request timed out. Please try again.")
    except Exception as e:
        logger.error(f"LLM error: {e}")
        raise ValueError(f"LLM service error: {str(e)}")
