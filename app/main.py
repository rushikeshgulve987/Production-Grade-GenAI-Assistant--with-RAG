"""
TrueAI Lab – Production RAG Assistant
FastAPI entrypoint
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from contextlib import asynccontextmanager
import os
import time

from app.routes import chat_router, auth_router, health_router
from app.services.indexer_service import index_documents
from app.utils.logger import get_logger

logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Index documents on startup."""
    logger.info("=" * 60)
    logger.info("  TrueAI Lab RAG Assistant – Starting up")
    logger.info("=" * 60)
    docs_path = os.path.join(os.path.dirname(__file__), "..", "docs.json")
    docs_path = os.path.abspath(docs_path)
    n = await index_documents(docs_path)
    logger.info(f"Knowledge base ready: {n} chunks indexed.")
    logger.info("=" * 60)
    yield
    logger.info("Shutting down TrueAI Lab RAG Assistant.")


app = FastAPI(
    title="TrueAI Lab RAG Assistant",
    description="Production-grade GenAI Chat Assistant with RAG, JWT Auth, and multi-provider LLM support.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request timing middleware ────────────────────────────────────────────────
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 2)
    response.headers["X-Process-Time-ms"] = str(duration)
    return response


# ── Global error handler ─────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(auth_router)

# ── Serve frontend ───────────────────────────────────────────────────────────
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
frontend_dir = os.path.abspath(frontend_dir)

if os.path.isdir(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        return FileResponse(os.path.join(frontend_dir, "index.html"))
