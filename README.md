# CodeGuardian AI

Autonomous AI code review platform for security, quality, performance, and architecture analysis.

## Features

- Authentication (JWT + HttpOnly refresh cookies via Next.js BFF)
- Organizations, teams, RBAC, invitations
- Project management with GitHub & Azure DevOps OAuth
- Commit-pinned source reviews (Celery worker)
- Static analysis + AI findings (LangGraph AI service)
- Monaco review UI, AI developer chat, reports & analytics
- Durable S3-compatible object storage for review sources

## Architecture

```
Browser → Next.js (Vercel)
            ↓
         FastAPI API (Railway)  ←→  Neon PostgreSQL
            ↓                        Railway Redis
         Celery worker (Railway) → AI service (Railway)
            ↓
         S3 / R2 object storage
```

Monorepo layout:

```
frontend/        Next.js App Router
backend/         FastAPI + SQLAlchemy + Alembic + Celery
ai-service/      FastAPI + LangGraph
docs/            Product & production docs
scripts/         Developer utilities
docker-compose.yml   Local development only
```

## Local setup

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend docs | http://localhost:8000/docs |
| AI docs | http://localhost:8001/docs |

```bash
./scripts/verify-health.sh
```

Default local storage: `STORAGE_BACKEND=local` (no cloud credentials required).

### Backend only

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend only

```bash
cd frontend
npm ci
npm run dev
```

## Tests

```bash
# Backend
cd backend && pytest -q

# Frontend
cd frontend && npm test && npm run lint && npm run typecheck && npm run build
```

## Production

Target topology: **Vercel + Railway + Neon + S3/R2**.

See:

- [docs/deployment.md](docs/deployment.md) — setup steps
- [docs/production.md](docs/production.md) — runbook, backups, incidents
- [.env.example](.env.example) — all variables (PUBLIC / SERVER / AI / WORKER)

Production requires `STORAGE_BACKEND=s3`, strong `JWT_SECRET` + dedicated `TOKEN_ENCRYPTION_KEY`, HTTPS cookies, and non-localhost OAuth callbacks.

**Do not** run `scripts/seed_dev.py` against production.

## Security notes

- Passwords: Argon2
- OAuth tokens: Fernet encryption at rest
- Invitation tokens: hashed, single-use, expiring
- Refresh tokens: HttpOnly cookies (not localStorage)
- AI keys: AI service only
- Source code treated as untrusted (prompt-injection boundaries + Monaco text)

## License

Proprietary — all rights reserved unless otherwise stated.
