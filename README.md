# TrueAI Lab – Production RAG Assistant

A production-grade Retrieval-Augmented Generation (RAG) chat assistant built with FastAPI, supporting multiple LLM providers and featuring JWT authentication, session memory, and a polished dark-mode frontend.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Browser / Client                         │
│              HTML + CSS + Vanilla JS Frontend                   │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST
┌────────────────────────────▼────────────────────────────────────┐
│                     FastAPI Application                         │
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────────┐  │
│  │ /health  │  │ /api/chat│  │/api/auth │  │  CORS + JWT    │  │
│  └──────────┘  └────┬─────┘  └──────────┘  └────────────────┘  │
│                     │                                           │
│  ┌──────────────────▼──────────────────────────────────────┐    │
│  │                  RAG Pipeline                           │    │
│  │                                                         │    │
│  │  1. embed_query()  →  Embedding API                    │    │
│  │  2. vector_store.query()  →  Cosine Similarity          │    │
│  │  3. Apply similarity threshold                          │    │
│  │  4. Build context from top-K chunks                    │    │
│  │  5. Inject context + history → LLM prompt              │    │
│  │  6. generate_response()  →  LLM API                    │    │
│  │  7. Store turn in memory_service                       │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                                                 │
│  ┌────────────────┐  ┌────────────────┐  ┌──────────────────┐  │
│  │  Vector Store  │  │  Memory Store  │  │  Embedding Svc   │  │
│  │  (In-Memory    │  │  (Session      │  │  (OpenAI /       │  │
│  │   NumPy)       │  │   History)     │  │   Gemini /       │  │
│  └────────────────┘  └────────────────┘  │   Local)         │  │
│                                          └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
     ┌────────▼──────┐            ┌─────────▼──────┐
     │  LLM API      │            │  Embedding API │
     │  OpenAI GPT-4o│            │  OpenAI Ada    │
     │  Claude 3.5   │            │  Gemini Embed  │
     │  Gemini 1.5   │            └────────────────┘
     │  Mistral Large│
     └───────────────┘
```

---

## RAG Workflow

```
docs.json
   │
   ├── Load documents
   ├── Chunk (word-level, configurable size + overlap)
   ├── Generate embeddings (batch API call)
   └── Store in InMemoryVectorStore (pre-normalised for cosine)

User Query
   │
   ├── Generate query embedding
   ├── Cosine similarity: score = q · v (normalised vectors → dot product = cosine)
   ├── Retrieve Top-K (default: 3) above threshold (default: 0.70)
   │     └── If no chunks pass: return fallback, skip LLM
   ├── Build context string from retrieved chunks
   ├── Load conversation history (last 5 pairs)
   ├── Format prompt: context + history + question
   ├── Call LLM API (T=0.2)
   └── Store turn, return response + metadata
```

---

## Embedding Strategy

- **Provider**: OpenAI `text-embedding-3-small` (1536-dim) or Gemini `text-embedding-004` (768-dim, padded)
- **Fallback**: Deterministic local embedding for demo/offline use
- **Normalisation**: All vectors are L2-normalised at insert time → dot product = cosine similarity at query time (O(N·d) via NumPy matrix multiply)
- **Chunking**: Word-count based with configurable overlap (default 400 words, 50-word overlap) to preserve context across chunk boundaries

---

## Similarity Search

```
similarity = (q / ||q||) · (v / ||v||)   [cosine similarity]
           = q_norm · v_norm              [pre-normalised → fast dot product]
```

Using NumPy batch multiply: `scores = matrix @ query_vec` — efficient even for thousands of chunks.

---

## Prompt Design

| Component | Purpose |
|---|---|
| System instruction | Scopes the assistant to TrueAI Lab topics |
| "Use ONLY the context" | Prevents hallucination / knowledge leakage |
| Retrieved context | Grounds the response to actual documents |
| Conversation history | Enables multi-turn follow-up questions |
| User question | The actual query |
| Temperature 0.2 | Reduces creativity/hallucination, improves factuality |

---

## Project Structure

```
project/
│
├── app/
│   ├── routes/          # FastAPI route handlers
│   │   ├── chat.py      # POST /api/chat, session history
│   │   ├── auth.py      # Register, login, JWT
│   │   └── health.py    # GET /health
│   ├── services/
│   │   ├── rag_service.py       # RAG orchestration pipeline
│   │   ├── embedding_service.py # OpenAI/Gemini/local embeddings
│   │   ├── llm_service.py       # Multi-provider LLM calls
│   │   ├── indexer_service.py   # doc loading, chunking, indexing
│   │   ├── memory_service.py    # Session conversation history
│   │   └── auth_service.py      # JWT + bcrypt auth (bonus)
│   ├── models/
│   │   └── schemas.py   # Pydantic request/response models
│   ├── vectorstore/
│   │   └── store.py     # NumPy in-memory vector store
│   ├── prompts/
│   │   └── README.md    # Prompt design documentation
│   ├── utils/
│   │   ├── logger.py    # Coloured structured logger
│   │   └── chunker.py   # Word-level text chunker
│   ├── config.py        # Pydantic settings
│   └── main.py          # FastAPI app, lifespan indexing
│
├── frontend/
│   ├── index.html       # Single-page app
│   ├── styles.css       # Dark editorial design
│   └── app.js           # Vanilla JS, session management
│
├── docs.json            # 10-document knowledge base
├── requirements.txt
├── run.py               # Server entrypoint
├── .env.example
└── README.md
```

---

## Setup & Installation

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/trueailab-rag-assistant
cd trueailab-rag-assistant
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Run

```bash
python run.py
# or: uvicorn app.main:app --reload
```

Open **http://localhost:8000**

### 4. API Docs

Interactive Swagger UI: **http://localhost:8000/docs**

---

## API Reference

### POST /api/chat

```json
// Request
{ "sessionId": "abc123", "message": "How do I reset my password?" }

// Response
{
  "reply": "Users can reset their password from Settings > Security > Reset Password...",
  "tokensUsed": 142,
  "retrievedChunks": 2,
  "chunks": [
    { "title": "Account & Password Management", "chunk_id": "account_password_0", "score": 0.89, "preview": "..." }
  ],
  "sessionId": "abc123",
  "timestamp": "2025-01-15T12:34:56.789"
}
```

### GET /health

```json
{ "status": "healthy", "vectorstore_docs": 12, "llm_provider": "claude", "embedding_provider": "openai", "version": "1.0.0" }
```

### POST /api/auth/register

```json
{ "username": "alice", "email": "alice@example.com", "password": "secret123" }
```

### POST /api/auth/login

```json
// Request
{ "username": "alice", "password": "secret123" }
// Response
{ "access_token": "eyJ...", "token_type": "bearer", "expires_in": 86400 }
```

---

## Bonus Features Implemented

- ✅ **JWT Authentication** – Register/login with bcrypt passwords + JWT tokens
- ✅ **Session Management** – Persistent session list in localStorage, server-side history per session
- ✅ **Multi-provider LLM** – OpenAI, Claude, Gemini, Mistral (env-configurable)
- ✅ **Multi-provider Embeddings** – OpenAI, Gemini, local fallback
- ✅ **Source attribution** – UI shows retrieved chunks with similarity scores
- ✅ **Request timing middleware** – X-Process-Time-ms header on all responses
- ✅ **Graceful fallback** – Demo mode if no API keys configured

---

## Deployment

### Render

```yaml
# render.yaml
services:
  - type: web
    name: trueailab-rag
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: python run.py
    envVars:
      - key: LLM_PROVIDER
        value: claude
      - key: CLAUDE_API_KEY
        sync: false
```

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "run.py"]
```

---

## Evaluation Checklist

| Criterion | Implementation |
|---|---|
| RAG Architecture (30%) | Full pipeline: load → chunk → embed → store → retrieve → prompt → LLM |
| Embedding & Similarity (25%) | Cosine similarity via normalised dot product, NumPy batch matrix multiply |
| LLM Integration (20%) | 4 providers, error handling, timeout, rate-limit detection, token logging |
| Prompt Design (10%) | Context + history + question, temperature 0.2, fallback for low-similarity |
| Frontend UI (5%) | Dark editorial SPA, session management, source drawer, typing indicator |
| Code Quality (10%) | Pydantic validation, structured logging, middleware, modular services |
| Bonus JWT Auth (+20%) | Register/login/token with bcrypt + jose |
