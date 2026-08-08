"""Azure DevOps OAuth (Microsoft Entra ID) helpers."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

import httpx
from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import AppError, ValidationAppError
from app.core.logging import get_logger

logger = get_logger(__name__)

OAUTH_STATE_PURPOSE = "azure_devops_oauth_state"
OAUTH_STATE_TTL_MINUTES = 10


class AzureDevOpsOAuthError(AppError):
    def __init__(self, message: str, *, code: str = "azure_devops_oauth_error") -> None:
        super().__init__(message, code=code)


def create_oauth_state(user_id: UUID) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "purpose": OAUTH_STATE_PURPOSE,
        "sub": str(user_id),
        "nonce": secrets.token_urlsafe(16),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=OAUTH_STATE_TTL_MINUTES)).timestamp()),
        "jti": secrets.token_urlsafe(12),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def parse_oauth_state(state: str) -> UUID:
    settings = get_settings()
    try:
        payload = jwt.decode(state, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise AzureDevOpsOAuthError(
            "Invalid or expired Azure DevOps authorization state.",
            code="azure_devops_oauth_state_invalid",
        ) from exc
    if payload.get("purpose") != OAUTH_STATE_PURPOSE:
        raise AzureDevOpsOAuthError(
            "Invalid Azure DevOps authorization state.",
            code="azure_devops_oauth_state_invalid",
        )
    try:
        return UUID(str(payload["sub"]))
    except (KeyError, ValueError, TypeError) as exc:
        raise AzureDevOpsOAuthError(
            "Invalid Azure DevOps authorization state.",
            code="azure_devops_oauth_state_invalid",
        ) from exc


def build_authorize_url(state: str) -> str:
    settings = get_settings()
    if not settings.azure_devops_client_id or not settings.azure_devops_client_secret:
        raise ValidationAppError(
            "Azure DevOps integration is not configured. "
            "Set AZURE_DEVOPS_CLIENT_ID and AZURE_DEVOPS_CLIENT_SECRET."
        )
    if not settings.azure_devops_redirect_uri:
        raise ValidationAppError("AZURE_DEVOPS_REDIRECT_URI is not configured.")
    query = urlencode(
        {
            "client_id": settings.azure_devops_client_id,
            "response_type": "code",
            "redirect_uri": settings.azure_devops_redirect_uri,
            "response_mode": "query",
            "scope": settings.azure_devops_scopes,
            "state": state,
        }
    )
    return f"{settings.azure_authorize_url()}?{query}"


def exchange_code_for_token(code: str) -> dict[str, Any]:
    settings = get_settings()
    if not code.strip():
        raise AzureDevOpsOAuthError("Missing Azure DevOps authorization code.")
    try:
        with httpx.Client(timeout=settings.azure_devops_api_timeout_seconds) as client:
            response = client.post(
                settings.azure_token_url(),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={
                    "client_id": settings.azure_devops_client_id,
                    "client_secret": settings.azure_devops_client_secret,
                    "code": code,
                    "redirect_uri": settings.azure_devops_redirect_uri,
                    "grant_type": "authorization_code",
                    "scope": settings.azure_devops_scopes,
                },
            )
    except httpx.HTTPError as exc:
        logger.warning("azure_token_exchange_network_error type=%s", type(exc).__name__)
        raise AzureDevOpsOAuthError(
            "Unable to reach Microsoft identity platform to complete authorization."
        ) from exc

    if response.status_code >= 400:
        raise AzureDevOpsOAuthError("Azure DevOps authorization was denied or failed.")

    data = response.json()
    if data.get("error") or not data.get("access_token"):
        raise AzureDevOpsOAuthError(
            "Azure DevOps authorization was denied or failed.",
            code="azure_devops_oauth_denied",
        )
    return data


def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        with httpx.Client(timeout=settings.azure_devops_api_timeout_seconds) as client:
            response = client.post(
                settings.azure_token_url(),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data={
                    "client_id": settings.azure_devops_client_id,
                    "client_secret": settings.azure_devops_client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                    "scope": settings.azure_devops_scopes,
                },
            )
    except httpx.HTTPError as exc:
        raise AzureDevOpsOAuthError("Unable to refresh Azure DevOps credentials.") from exc
    if response.status_code >= 400 or not response.json().get("access_token"):
        raise AzureDevOpsOAuthError(
            "Azure DevOps credentials expired. Reconnect Azure DevOps.",
            code="azure_devops_token_expired",
        )
    return response.json()


def frontend_redirect(path: str = "/integrations", **params: str) -> str:
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    cleaned = path if path.startswith("/") else f"/{path}"
    if "://" in cleaned or ".." in cleaned:
        cleaned = "/integrations"
    query = urlencode({key: value for key, value in params.items() if value})
    return f"{base}{cleaned}?{query}" if query else f"{base}{cleaned}"
