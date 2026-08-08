# CodeGuardian AI

Autonomous AI code review platform for security, quality, performance, and architecture analysis.

**Phase 4 — Real Dashboard + Backend Data** is implemented. Authenticated users see live project/review metrics from PostgreSQL.

Open http://localhost:3000/login after starting services.

## Architecture

```
codeguardian-ai/
├── frontend/       # Next.js (App Router) + TypeScript + Tailwind
├── backend/        # FastAPI + SQLAlchemy + Alembic
├── ai-service/     # FastAPI + LangGraph (AI analysis service)
├── infrastructure/ # Infra notes and future IaC
├── docs/           # Product & architecture docs
├── scripts/        # Developer utility scripts
└── docker-compose.yml
```

### Service communication

```
Browser → Frontend (:3000)
            ↓
         Backend (:8000)  ←→  PostgreSQL (:5432)
            ↓                 Redis (:6379)
         AI Service (:8001)
```

All service URLs are configured via environment variables (see `.env.example`).

Production target (not deployed yet):

- Next.js → Vercel (`NEXT_PUBLIC_API_URL`)
- FastAPI / AI / worker / Redis → Railway
- PostgreSQL → Neon

## Prerequisites

- Docker & Docker Compose (recommended)
- Node.js 22+ (local frontend development)
- Python 3.12+ (local backend / AI service development)

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

Then open:

| Service    | URL                         |
|------------|-----------------------------|
| Frontend   | http://localhost:3000       |
| Backend    | http://localhost:8000/docs  |
| AI Service | http://localhost:8001/docs  |
| Health     | http://localhost:3000/api/health |

Verify all health endpoints:

```bash
./scripts/verify-health.sh
```

## Local development (without Docker)

### 1. Infrastructure

Start PostgreSQL and Redis (Docker recommended even for local app processes):

```bash
docker compose up -d postgres redis
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian
export REDIS_URL=redis://localhost:6379/0
export AI_SERVICE_URL=http://localhost:8001
export CORS_ORIGINS=http://localhost:3000
export FRONTEND_URL=http://localhost:3000
export JWT_SECRET=dev-secret
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Optional Phase 4 seed data:

```bash
python ../scripts/seed_dev.py
# developer@codeguardian.ai / SecurePass1
```

### 3. AI service

```bash
cd ai-service
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=  # optional until later phases
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

### 4. Frontend

```bash
cd frontend
npm install
export NEXT_PUBLIC_API_URL=http://localhost:8000
export NEXT_PUBLIC_AI_SERVICE_URL=http://localhost:8001
npm run dev
```

## Tests

```bash
# Backend
cd backend && source .venv/bin/activate && pytest -q

# AI service
cd ai-service && source .venv/bin/activate && pytest -q

# Frontend
cd frontend && npm test && npm run lint && npm run typecheck && npm run build
```

## Health checks

| Endpoint | Purpose |
|----------|---------|
| `GET /health/live` (backend, ai-service) | Process liveness |
| `GET /health` (backend) | Postgres + Redis + AI service probes |
| `GET /health` (ai-service) | Coordinator + OpenAI config status |
| `GET /api/health` (frontend) | Aggregated platform health |

## Environment variables

Copy `.env.example` → `.env`. Never commit secrets.

Key placeholders:

- `DATABASE_URL`
- `REDIS_URL`
- `JWT_SECRET`
- `FRONTEND_URL` / `CORS_ORIGINS`
- `NEXT_PUBLIC_API_URL`
- `OPENAI_API_KEY`
- `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`

## Development phases

| Phase | Status | Scope |
|-------|--------|-------|
| 1 Foundation | Complete | Monorepo, services, Docker, health checks |
| 2 Design system | Complete | Theme, layout, reusable UI, dashboard preview |
| 3 Authentication | Complete | JWT auth, protected routes, sessions |
| 4 Dashboard data | Complete | Projects/reviews API + live dashboard |
| 5 Project management | Complete | Lifecycle, settings, activity, abstractions |
| 6 AI review engine | **Current** | Worker queue, static + AI analysis pipeline |
| 7–12 | Planned | Review editor → enterprise |

Stop after Phase 6 until explicitly instructed to proceed.

## License

Proprietary — all rights reserved.
