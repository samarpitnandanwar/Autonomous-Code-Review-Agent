# CodeGuardian AI — Production Runbook

## Architecture

| Layer | Technology | Hosting |
|-------|------------|---------|
| Frontend | Next.js 16 | Vercel |
| API | FastAPI | Railway |
| AI service | FastAPI + LangGraph | Railway (private) |
| Review worker | Celery | Railway (private) |
| Redis | Redis 7 | Railway |
| PostgreSQL | Postgres 16 | Neon |
| Object storage | S3-compatible | Cloudflare R2 (or AWS S3 / MinIO) |

```
Browser → Vercel (Next.js + BFF /api/auth/*)
            ↓ HTTPS
         Railway FastAPI API
            ↓          ↓              ↓
         Neon PG    Railway Redis   S3/R2
            ↓          ↓
         Celery worker → AI service (internal)
```

## Health checks

| Endpoint | Purpose |
|----------|---------|
| `GET /health/live` | Process alive |
| `GET /health/ready` | Postgres + Redis required; AI may be degraded |
| `GET /health` | Full dependency probe |

Worker has no public port — monitor via Railway logs / Celery events.

## Secrets (never commit)

Required in production:

- `JWT_SECRET` (32+ chars, unique)
- `TOKEN_ENCRYPTION_KEY` (dedicated, ≠ JWT_SECRET)
- `DATABASE_URL` (Neon, SSL)
- `REDIS_URL`
- `STORAGE_BACKEND=s3` + S3 credentials/bucket
- `FRONTEND_URL` / `CORS_ORIGINS` (HTTPS frontend origin only)
- `REFRESH_COOKIE_SECURE=true`
- `REVIEW_SYNC_FALLBACK=false`
- `AI_SERVICE_TOKEN` (shared backend ↔ AI)
- `OPENAI_API_KEY` (**AI service only**)
- GitHub / Azure OAuth client secrets + production redirect URIs

## Database migrations

```bash
# From backend image / release job — never auto-downgrade
alembic upgrade head
```

Current head: `20260808_0009` (organizations/RBAC).

**Never** run in production: `drop database`, `drop_all`, `alembic downgrade base`, `seed_dev.py`.

## Backup / restore

- **Neon**: enable automated backups / point-in-time recovery in the Neon console. Document restore via Neon UI → new branch/database → update `DATABASE_URL`.
- **Object storage**: enable versioning + lifecycle rules (see deployment.md). Do not delete active review prefixes `projects/*/reviews/*/`.
- **Rollback**: prefer forward-fix migrations. Schema rollback only with an explicit, reviewed downgrade plan and a Neon restore point.

## Logging / incidents

Inspect:

1. Vercel function logs (BFF + frontend)
2. Railway API logs
3. Railway worker logs (`review_status_changed review_id=...`)
4. Railway AI logs
5. Neon metrics
6. Object storage access/error metrics

Never log: passwords, JWTs, refresh tokens, OAuth tokens, OpenAI keys, storage secrets, invitation tokens, `Authorization` headers.

## Common errors

| Symptom | Check |
|---------|-------|
| Reviews stuck QUEUED | Worker running? Redis URL? `REVIEW_SYNC_FALLBACK` |
| PARTIAL reviews | OpenAI key on AI service? AI token mismatch? |
| Monaco empty source | S3 credentials / bucket; review file keys |
| OAuth callback fail | Redirect URI exact match; HTTPS |
| CORS errors | `CORS_ORIGINS` equals frontend origin |
| Cookie not set | Secure cookies need HTTPS; BFF path `/` |

## Incident response (short)

1. Confirm `/health/ready` on API.
2. Pause traffic if data-corrupting (rare).
3. Check worker logs for failing `review_id`.
4. Restore Neon PITR only if data loss confirmed.
5. Rotate leaked secrets immediately (`JWT_SECRET`, OAuth, storage, AI).
