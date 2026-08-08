"""Optional shared-secret auth for backend → AI service calls."""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_ai_service_token(
    authorization: str | None = Header(default=None),
    x_ai_service_token: str | None = Header(default=None, alias="X-AI-Service-Token"),
) -> None:
    settings = get_settings()
    expected = (settings.ai_service_token or "").strip()
    if not expected:
        # Development: token optional. Production should set AI_SERVICE_TOKEN.
        if settings.environment.strip().lower() in {"production", "prod"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service token is not configured.",
            )
        return

    provided = (x_ai_service_token or "").strip()
    if not provided and authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer":
            provided = value.strip()
    if provided != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized.",
        )
