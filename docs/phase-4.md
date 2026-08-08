# Phase 4 — Real Dashboard + Backend Data

## Goals

- Replace Phase 2 mock dashboard metrics with authenticated FastAPI + PostgreSQL data
- Add Project, Review, and ReviewFinding models with ownership isolation
- Wire dashboard, projects, and reviews pages to the centralized API client
- Keep Phase 2 design system visuals; no AI review engine yet

## Database models

- `User` / `AuthSession` (from Phase 3)
- `Project`
- `Review`
- `ReviewFinding`

Alembic revision: `20260808_0002_create_projects_reviews_findings`

## API endpoints

- `GET /api/v1/dashboard/summary`
- `GET /api/v1/dashboard/activity`
- `GET|POST /api/v1/projects`
- `GET /api/v1/projects/{project_id}`
- `GET /api/v1/projects/{project_id}/reviews`
- `POST /api/v1/projects/{project_id}/reviews/dev` (dev sample review only)
- `GET /api/v1/reviews/recent`
- `GET /api/v1/reviews/{review_id}`

All project/review reads are scoped to the authenticated user.

## Frontend pages

- `/dashboard` — live summary, charts, activity
- `/projects` — search, create modal, project cards
- `/projects/[projectId]` — details + review history + Start Review (dev)
- `/reviews` — filtered review list
- `/reviews/[reviewId]` — status, counts, findings foundation

## Seed (local development only)

```bash
cd backend && source .venv/bin/activate
export DATABASE_URL=postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian
export JWT_SECRET=dev-secret
python ../scripts/seed_dev.py
```

Login: `developer@codeguardian.ai` / `SecurePass1`

Re-running the seed resets that user's projects/reviews/findings.

## Deferred

- AI / LangGraph review engine (Phase 6+)
- GitHub / Azure DevOps OAuth + cloning
- Monaco review editor (Phase 7)
- Background workers / Redis job queue for reviews
