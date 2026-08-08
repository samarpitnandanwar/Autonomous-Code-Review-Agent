"""GitHub OAuth state + token exchange helpers."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import AppError, ValidationAppError
from app.core.logging import get_logger
from app.services.github_client import GitHubAPIError

import httpx

logger = get_logger(__name__)

OAUTH_STATE_PURPOSE = "github_oauth_state"
OAUTH_STATE_TTL_MINUTES = 10


class GitHubOAuthError(AppError):
    def __init__(self, message: str, *, code: str = "github_oauth_error") -> None:
        super().__init__(message, code=code)


def create_oauth_state(user_id: UUID) -> str:
    """Create a signed OAuth state bound to the authenticated user (CSRF protection)."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "purpose": OAUTH_STATE_PURPOSE,
        "sub": str(user_id),
        "nonce": secrets.token_urlsafe(16),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=OAUTH_STATE_TTL_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def parse_oauth_state(state: str) -> UUID:
    settings = get_settings()
    try:
        payload = jwt.decode(state, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise GitHubOAuthError(
            "Invalid or expired GitHub authorization state.",
            code="github_oauth_state_invalid",
        ) from exc
    if payload.get("purpose") != OAUTH_STATE_PURPOSE:
        raise GitHubOAuthError(
            "Invalid GitHub authorization state.",
            code="github_oauth_state_invalid",
        )
    try:
        return UUID(str(payload["sub"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise GitHubOAuthError(
            "Invalid GitHub authorization state.",
            code="github_oauth_state_invalid",
        ) from exc


def build_authorize_url(state: str) -> str:
    settings = get_settings()
    if not settings.github_client_id or not settings.github_client_secret:
        raise ValidationAppError(
            "GitHub integration is not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET."
        )
    if not settings.github_redirect_uri:
        raise ValidationAppError("GITHUB_REDIRECT_URI is not configured.")
    scopes = ",".join(
        part.strip() for part in settings.github_oauth_scopes.split(",") if part.strip()
    )
    query = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_redirect_uri,
            "scope": scopes,
            "state": state,
            "allow_signup": "false",
        }
    )
    return f"{settings.github_authorize_url}?{query}"


def exchange_code_for_token(code: str) -> tuple[str, str]:
    """Exchange authorization code for access token. Returns (token, scopes)."""
    settings = get_settings()
    if not code.strip():
        raise GitHubOAuthError("Missing GitHub authorization code.")
    try:
        with httpx.Client(timeout=settings.github_api_timeout_seconds) as client:
            response = client.post(
                settings.github_token_url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "CodeGuardian-AI",
                },
                data={
                    "client_id": settings.github_client_id,
                    "client_secret": settings.github_client_secret,
                    "code": code,
                    "redirect_uri": settings.github_redirect_uri,
                },
            )
    except httpx.HTTPError as exc:
        logger.warning("github_token_exchange_network_error type=%s", type(exc).__name__)
        raise GitHubOAuthError("Unable to reach GitHub to complete authorization.") from exc

    if response.status_code >= 400:
        raise GitHubOAuthError("GitHub rejected the authorization code.")

    data: dict[str, Any] = response.json()
    if data.get("error"):
        # Never echo client_secret or tokens.
        raise GitHubOAuthError(
            "GitHub authorization was denied or failed.",
            code="github_oauth_denied",
        )
    token = data.get("access_token")
    if not token:
        raise GitHubOAuthError("GitHub did not return an access token.")
    scopes = str(data.get("scope") or settings.github_oauth_scopes)
    return str(token), scopes


def frontend_redirect(path: str = "/integrations", **params: str) -> str:
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    # Only allow relative paths under the frontend origin.
    cleaned = path if path.startswith("/") else f"/{path}"
    if "://" in cleaned or ".." in cleaned:
        cleaned = "/integrations"
    query = urlencode({key: value for key, value in params.items() if value})
    return f"{base}{cleaned}?{query}" if query else f"{base}{cleaned}"


def map_github_error(exc: Exception) -> AppError:
    if isinstance(exc, AppError):
        return exc
    if isinstance(exc, GitHubAPIError):
        return exc
    logger.warning("github_unexpected_error type=%s", type(exc).__name__)
    return AppError("GitHub request failed. Please try again.", code="github_error")
