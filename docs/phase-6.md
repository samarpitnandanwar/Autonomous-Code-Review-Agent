# Phase 6 — Autonomous AI Code Review Engine

## Architecture

```
POST /projects/{id}/reviews/start
        → Review(status=queued)
        → Celery (Redis)
        → review-worker pipeline
              PREPARING → SCANNING → ANALYZING → AGGREGATING
        → AI service /api/v1/analyze (LangGraph agents)
        → COMPLETED | PARTIAL | FAILED
```

## Worker

```bash
cd backend && source .venv/bin/activate
export DATABASE_URL=... REDIS_URL=... AI_SERVICE_URL=...
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO
```

Or Docker Compose service: `review-worker`.

For local API tests without Celery: `REVIEW_INLINE=true`.

## Static analysis

- Heuristic pattern analyzer (always available)
- Ruff (when installed on the worker)

No untrusted repository dependency installation or code execution.

## AI agents

Bug, Security, Performance, Architecture, Quality, Documentation, Testing

OpenAI key lives only in `ai-service` (`OPENAI_API_KEY`).
If unavailable, review completes as `partial` with static findings only.

## Scoring

Deterministic 0–10 dimension scores from findings (severity × confidence weight).
Overall = weighted average of security/reliability/performance/architecture/maintainability/testing.

## Deferred

GitHub/Azure cloning, Monaco editor, sandboxed code execution, RAG, PR comments.
