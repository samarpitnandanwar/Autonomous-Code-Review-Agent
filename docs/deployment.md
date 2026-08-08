# CodeGuardian AI — Deployment Guide

## Prerequisites

- GitHub repo with `main` containing the full application
- Vercel project (frontend)
- Railway project (API, AI, worker, Redis)
- Neon project (PostgreSQL)
- S3-compatible bucket (Cloudflare R2 recommended)
- GitHub OAuth App + Microsoft Entra app (Azure DevOps)

## 1. Neon PostgreSQL

1. Create a production Neon project.
2. Copy the pooled `DATABASE_URL` (SSL).
3. Server-side only — never expose to Next.js `NEXT_PUBLIC_*`.

Migrate:

```bash
cd backend
export DATABASE_URL="postgresql+psycopg2://..."
alembic upgrade head
```

Verify tables: users, auth_sessions, organizations, teams, projects, reviews, findings, github_connections, azure_devops_connections, chat tables, activities.

## 2. Redis (Railway)

Create Railway Redis. Set:

```
REDIS_URL=redis://default:<password>@<host>:6379/0
```

Used by Celery broker/result backend and health probes.

## 3. Object storage (R2 / S3)

Create a **private** bucket. Configure:

```
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=https://<accountid>.r2.cloudflarestorage.com
S3_REGION=auto
S3_BUCKET=codeguardian-prod
S3_ACCESS_KEY_ID=...
S3_SECRET_ACCESS_KEY=...
S3_KEY_PREFIX=codeguardian
```

Suggested lifecycle rule: expire temporary upload objects under `*/uploads/` after 30–90 days; retain `*/reviews/*/files/` for `REVIEW_ARTIFACT_RETENTION_DAYS` (default 90). Configure in the provider console if not automated in-app.

## 4. Railway services

Create four services from the same GitHub repo:

| Service | Dockerfile / command | Public |
|---------|----------------------|--------|
| `codeguardian-api` | `backend/Dockerfile` | Yes |
| `codeguardian-worker` | `backend/Dockerfile.worker` | **No** |
| `codeguardian-ai` | `ai-service/Dockerfile` | Prefer private |
| Redis | Railway Redis plugin | **No** |

API start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (image CMD).  
Healthcheck path: `/health/ready`.

Shared env on API + worker: `DATABASE_URL`, `REDIS_URL`, storage, JWT, token encryption, OAuth, `AI_SERVICE_URL`, `AI_SERVICE_TOKEN`, `REVIEW_SYNC_FALLBACK=false`, `ENVIRONMENT=production`, `FRONTEND_URL`, `CORS_ORIGINS`, `REFRESH_COOKIE_SECURE=true`.

AI-only: `OPENAI_API_KEY`, matching `AI_SERVICE_TOKEN`, `ENVIRONMENT=production`.

## 5. Vercel frontend

Root directory: `frontend`.

Env:

```
NEXT_PUBLIC_API_URL=https://<api-host>
# Prefer routing AI only via backend; if set, never put secrets here.
NEXT_PUBLIC_AI_SERVICE_URL=https://<api-host>
NODE_ENV=production
```

BFF cookies (`cg_refresh`) stay on the Next.js origin (`path=/`, `httpOnly`, `secure` in production).

## 6. OAuth production callbacks

GitHub App callback:

```
https://<api-host>/api/v1/github/callback
```

Azure / Entra redirect:

```
https://<api-host>/api/v1/azure-devops/callback
```

Set matching `GITHUB_REDIRECT_URI` / `AZURE_DEVOPS_REDIRECT_URI`.

## 7. Domains

Recommended:

- Frontend: `https://app.example.com` → Vercel
- API: `https://api.example.com` → Railway

Until custom domains exist, use Vercel + Railway generated HTTPS URLs and set `FRONTEND_URL` / `CORS_ORIGINS` / `NEXT_PUBLIC_API_URL` accordingly.

## 8. Release process

1. Merge Phase 13 into `main`.
2. CI green on `main`.
3. Configure secrets in Vercel + Railway + Neon + R2.
4. Run `alembic upgrade head` against Neon.
5. Deploy Railway API → AI → worker.
6. Deploy Vercel production.
7. Smoke test (auth, org, GitHub, Azure, review, chat, reports).
8. Record production URLs (not secrets).

## 9. Smoke checklist

- [ ] Register / login / refresh / logout / logout-all
- [ ] Create organization / invite / accept / team / project access
- [ ] Cross-tenant denial
- [ ] GitHub connect → review → findings → Monaco → AI chat → reports
- [ ] Azure connect → review → findings
- [ ] Source survives worker restart (object storage)
- [ ] AI unavailable → PARTIAL (not false COMPLETED)
- [ ] No localhost in production browser network calls
- [ ] `/health/ready` returns ok

## 10. Do not

- Deploy from arbitrary Cursor phase branches
- Run `seed_dev.py` in production
- Put `OPENAI_API_KEY` or DB/Redis/storage secrets in `NEXT_PUBLIC_*`
- Use `STORAGE_BACKEND=local` in production
- Allow `CORS_ORIGINS=*`
