# Phase 5 — Project Management

## Goals

- Professional project lifecycle: create, edit, archive, restore, delete
- Project settings (general, repository, review rules, danger zone)
- Activity audit trail, health derived from reviews
- Backend search / filter / sort / pagination
- Repository provider + storage abstractions (no OAuth/API yet)
- ZIP upload validation foundation (no code execution)

## Database

Migration: `20260808_0003`

- `projects.archived_at`
- `projects.default_severity`
- `projects.enabled_categories` (JSONB)
- `project_activities` table
- Provider value `none` supported

Health values: `healthy` | `warning` | `critical` | `no_data`

## Key endpoints

- `PATCH /api/v1/projects/{id}`
- `POST /api/v1/projects/{id}/archive`
- `POST /api/v1/projects/{id}/restore`
- `DELETE /api/v1/projects/{id}` (typed name confirmation)
- `GET /api/v1/projects/{id}/activity`
- `GET /api/v1/projects/{id}/findings`
- `POST /api/v1/projects/{id}/reviews/start`
- `POST /api/v1/projects/{id}/uploads/zip`
- List filters: `search`, `status`, `provider`, `language`, `sort_by`, `sort_dir`

## Frontend routes

- `/projects` — search, filters, create
- `/projects/[projectId]` — tabs: overview, reviews, findings, activity
- `/projects/[projectId]/settings` — general / repository / review / danger zone

## Deferred

- AI review engine (Phase 6)
- GitHub / Azure OAuth + cloning
- Object storage backends beyond local filesystem
- Monaco editor
