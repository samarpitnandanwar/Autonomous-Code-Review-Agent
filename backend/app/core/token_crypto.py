"""Encrypt third-party credentials at rest (Fernet)."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.exceptions import AppError


def _derive_fernet_key(raw: str) -> bytes:
    """Accept a Fernet key or derive one from an arbitrary secret string."""
    cleaned = raw.strip()
    if not cleaned:
        raise AppError(
            "TOKEN_ENCRYPTION_KEY is not configured.",
            code="encryption_not_configured",
        )
    try:
        # Validate Fernet key format.
        Fernet(cleaned.encode("utf-8"))
        return cleaned.encode("utf-8")
    except Exception:
        digest = hashlib.sha256(cleaned.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    settings = get_settings()
    key_material = settings.token_encryption_key or settings.jwt_secret
    return Fernet(_derive_fernet_key(key_material))


def encrypt_secret(value: str) -> str:
    if not value:
        raise ValueError("Cannot encrypt empty secret.")
    return get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str) -> str:
    if not token:
        raise ValueError("Cannot decrypt empty token.")
    try:
        return get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppError(
            "Stored credential could not be decrypted.",
            code="token_decrypt_failed",
        ) from exc
