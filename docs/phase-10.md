# Phase 10 — GitHub Integration

## Architecture

```
CodeGuardian user
    ↓ OAuth (signed state)
GitHub OAuth App
    ↓ encrypted access token at rest
GitHubConnection
    ↓ REST API (repos / branches / zipball)
GitHubService
    ↓ pinned commit SHA
Existing review pipeline (Celery / inline)
```

## Auth model

Phase 10 uses a **GitHub OAuth App** (authorization code flow).

- Tokens are encrypted with Fernet (`TOKEN_ENCRYPTION_KEY` / derived from `JWT_SECRET`).
- Tokens are never returned to the frontend or logged.
- Source is downloaded via authenticated zipball API — no `git clone` with embedded credentials.

## Source safety

Downloaded archives reuse Phase 6 ZIP validation + isolated workspace extraction
(path traversal, symlink, size, and file-count limits).

## Deferred

- GitHub App installation tokens / org installs
- Webhooks, PR comments, automatic fixes
- Azure DevOps
