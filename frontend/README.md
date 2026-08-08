# CodeGuardian AI — Frontend

Next.js App Router frontend for CodeGuardian AI.

## Phase 2

- Dark-first CodeGuardian design system
- App shell (sidebar, navbar, breadcrumbs, command menu)
- Reusable UI + domain components
- Dashboard preview with isolated mock data (`lib/mock-data`)

## Commands

```bash
npm install
npm run dev
npm run lint
npm run typecheck
npm test
npm run build
```

Key routes:

- `/` — landing + platform health
- `/dashboard` — design system dashboard
- `/projects`, `/reviews`, `/reports`, `/ai-chat`, `/analytics`, `/settings`, `/integrations`

Environment variables:

- `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`)
- `NEXT_PUBLIC_AI_SERVICE_URL` (default `http://localhost:8001`)
