# Phase 3 — Authentication

## Goals

- Email/password registration and login
- JWT access tokens + revocable refresh sessions in PostgreSQL
- Protected frontend routes with httpOnly refresh cookies via Next.js BFF
- Design-system-aligned auth pages

## Endpoints

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/logout-all`
- `GET /api/v1/auth/me`

Frontend BFF mirrors these under `/api/auth/*` and binds the refresh cookie to the Next.js origin.

## Deferred

- OAuth providers
- Organizations / RBAC
- Password reset email delivery
