"""Production settings guard tests."""

from __future__ import annotations

import pytest

from app.core.config import Settings


def test_production_rejects_weak_jwt() -> None:
    settings = Settings(
        environment="production",
        jwt_secret="change-me-in-production",
        token_encryption_key="a" * 40,
        frontend_url="https://app.example.com",
        cors_origins="https://app.example.com",
        refresh_cookie_secure=True,
        storage_backend="s3",
        review_sync_fallback=False,
        github_redirect_uri="https://api.example.com/api/v1/github/callback",
        azure_devops_redirect_uri="https://api.example.com/api/v1/azure-devops/callback",
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        settings.validate_production_settings()


def test_production_accepts_strong_config() -> None:
    settings = Settings(
        environment="production",
        jwt_secret="x" * 48,
        token_encryption_key="y" * 48,
        frontend_url="https://app.example.com",
        cors_origins="https://app.example.com",
        refresh_cookie_secure=True,
        storage_backend="s3",
        review_sync_fallback=False,
        github_redirect_uri="https://api.example.com/api/v1/github/callback",
        azure_devops_redirect_uri="https://api.example.com/api/v1/azure-devops/callback",
    )
    settings.validate_production_settings()
