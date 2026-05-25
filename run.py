#!/usr/bin/env python3
"""
Entry point for TrueAI Lab RAG Assistant.
Run: python run.py
"""
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "false").lower() == "true"

    print(f"\n🚀 TrueAI Lab RAG Assistant")
    print(f"   Running on: http://{host}:{port}")
    print(f"   API Docs:   http://{host}:{port}/docs")
    print(f"   Health:     http://{host}:{port}/health\n")

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info",
    )
