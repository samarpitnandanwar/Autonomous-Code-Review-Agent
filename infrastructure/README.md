# Infrastructure

Phase 1 uses Docker Compose for local development:

- `postgres` — PostgreSQL 16
- `redis` — Redis 7
- `backend` — FastAPI API
- `ai-service` — AI analysis API
- `frontend` — Next.js UI

Future phases may add Kubernetes manifests, Terraform, and sandboxed analysis workers under this directory.
