# Phase 1 — Foundation

## Goals

- Establish the monorepo layout defined in the product architecture
- Boot Frontend, Backend, AI Service, PostgreSQL, and Redis
- Provide health checks that prove inter-service communication
- Keep secrets out of source control

## Delivered

- Next.js App Router frontend with dark CodeGuardian branding shell
- FastAPI backend with `/health` and `/health/live`
- FastAPI AI service with coordinator stub and `/health`
- Docker Compose stack for all five services
- `.env.example`, root `.gitignore`, verification script
- Initial pytest suites for backend and AI service

## Out of scope (later phases)

- Authentication, projects, reviews, Monaco UI, chat, reports
- Real LangGraph agent execution
- GitHub / Azure DevOps OAuth
