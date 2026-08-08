# Phase 8 — AI Developer Chat

## Architecture

```
Next.js /ai-chat
  → FastAPI /api/v1/chat/*
  → ChatContextBuilder (ownership + bounded context)
  → AI service POST /api/v1/chat
  → LangGraph ChatAssistant
  → OpenAI (optional)
```

`OPENAI_API_KEY` lives only in the AI service environment.

## Endpoints

### Backend
- `POST /api/v1/chat/conversations`
- `GET /api/v1/chat/conversations`
- `GET /api/v1/chat/conversations/{id}`
- `PATCH /api/v1/chat/conversations/{id}`
- `DELETE /api/v1/chat/conversations/{id}`
- `GET /api/v1/chat/conversations/{id}/messages`
- `POST /api/v1/chat/conversations/{id}/messages` (rate limited)

### AI service
- `POST /api/v1/chat`

## Context priority

1. Current finding
2. Source excerpt around the finding
3. Related findings
4. Review summary / scores
5. Project metadata

## Ask AI from review

Finding details → **Ask AI** opens `/ai-chat` with `project_id`, `review_id`, `finding_id`, and a starter prompt. Backend rebuilds authoritative context.

## Deferred

Streaming responses, RAG/embeddings, automatic code application.
