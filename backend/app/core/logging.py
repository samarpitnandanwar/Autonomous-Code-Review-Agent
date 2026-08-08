"""Structured logging configuration."""

import logging
import sys
from typing import Any


def configure_logging(level: str = "INFO") -> None:
    """Configure application-wide structured logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        stream=sys.stdout,
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


SENSITIVE_KEYS = {
    "password",
    "access_token",
    "refresh_token",
    "token",
    "api_key",
    "secret",
    "authorization",
    "jwt_secret",
    "openai_api_key",
}


def redact_sensitive(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of data with sensitive values redacted."""
    redacted: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_KEYS or any(s in key.lower() for s in ("password", "secret", "token", "api_key")):
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value
    return redacted
