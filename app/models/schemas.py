from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


# ── Request / Response ──────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    sessionId: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=4096)

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be empty or whitespace.")
        return v.strip()

    @field_validator("sessionId")
    @classmethod
    def session_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("sessionId cannot be empty.")
        return v.strip()


class RetrievedChunk(BaseModel):
    title: str
    chunk_id: str
    score: float
    preview: str


class ChatResponse(BaseModel):
    reply: str
    tokensUsed: int
    retrievedChunks: int
    chunks: List[RetrievedChunk] = []
    sessionId: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


# ── History ──────────────────────────────────────────────────────────────────

class MessagePair(BaseModel):
    user: str
    assistant: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# ── Health ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    vectorstore_docs: int
    llm_provider: str
    embedding_provider: str
    version: str = "1.0.0"
