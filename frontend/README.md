# CodeGuardian AI — Frontend

Next.js App Router frontend for CodeGuardian AI.

## Phase 1

- Dark branded landing page
- Aggregated health API at `/api/health`
- Environment-driven backend / AI service URLs

## Commands

```bash
npm install
npm run dev
npm run lint
npm run typecheck
npm test
```

Environment variables:

- `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`)
- `NEXT_PUBLIC_AI_SERVICE_URL` (default `http://localhost:8001`)
