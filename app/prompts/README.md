# Prompt Templates

The RAG prompt is defined in `app/services/llm_service.py` → `_build_prompt()`.

## Structure

```
You are a helpful, precise assistant for TrueAI Lab.

Use ONLY the provided context to answer the user's question.
If the context does not contain enough information, say so clearly.
Be concise, accurate, and professional.

Context:
{retrieved_context}

Conversation History:
{history}

User Question: {user_question}

Answer:
```

## Design Decisions

| Decision | Reason |
|---|---|
| Temperature 0.2 | Reduces hallucination while keeping fluency |
| "Use ONLY the provided context" | Grounds responses to retrieved knowledge |
| History included | Enables multi-turn conversation |
| Fallback before LLM | Saves tokens when no relevant chunks found |
