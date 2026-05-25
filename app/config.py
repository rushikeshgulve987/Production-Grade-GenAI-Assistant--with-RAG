from pydantic_settings import BaseSettings
from typing import Literal
import os


class Settings(BaseSettings):
    # LLM
    llm_provider: Literal["openai", "gemini", "claude", "mistral"] = "claude"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    claude_api_key: str = ""
    mistral_api_key: str = ""

    # Embeddings
    embedding_provider: Literal["openai", "gemini"] = "openai"

    # RAG
    top_k: int = 3
    similarity_threshold: float = 0.70
    chunk_size: int = 400
    chunk_overlap: int = 50

    # Memory
    max_history_pairs: int = 5

    # JWT
    jwt_secret_key: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
