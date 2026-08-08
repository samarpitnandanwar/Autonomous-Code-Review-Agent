"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Backend runtime settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CodeGuardian AI Backend"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"

    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = (
        "postgresql+psycopg2://codeguardian:codeguardian@postgres:5432/codeguardian"
    )
    redis_url: str = "redis://redis:6379/0"
    ai_service_url: str = "http://ai-service:8001"
    frontend_url: str = "http://localhost:3000"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    refresh_cookie_name: str = "cg_refresh"
    refresh_cookie_secure: bool = False
    refresh_cookie_samesite: str = "lax"
    refresh_cookie_path: str = "/api/v1/auth"

    cors_origins: str = "http://localhost:3000,http://frontend:3000"

    auth_rate_limit: str = "10/minute"

    # Isolated local upload root (object storage later). Never expose this path to clients.
    upload_storage_path: str = "/tmp/codeguardian-uploads"
    max_zip_upload_mb: int = 50
    storage_backend: str = "local"  # local | s3
    s3_endpoint_url: str = ""
    s3_region: str = "auto"
    s3_bucket: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_key_prefix: str = "codeguardian"

    # Service-to-service auth between backend and AI service (optional in development)
    ai_service_token: str = ""

    # Email delivery (Phase 13). Provider: mock | smtp | console
    email_provider: str = "mock"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@codeguardian.local"
    smtp_use_tls: bool = True

    # Production hardening
    enable_docs: bool = True
    trusted_hosts: str = ""
    review_artifact_retention_days: int = 90

    # Phase 6 review engine limits
    max_review_files: int = 400
    max_review_file_size: int = 262144
    max_total_source_size: int = 20971520
    max_ai_context_size: int = 80000
    max_ai_chunks: int = 24
    review_timeout_seconds: int = 600
    ai_request_timeout_seconds: int = 120
    review_inline: bool = False
    review_sync_fallback: bool = True

    # Phase 8 developer chat
    max_chat_context_files: int = 3
    max_chat_context_chars: int = 24000
    max_chat_history_messages: int = 20
    max_chat_message_length: int = 4000
    max_chat_source_file_size: int = 262144
    chat_rate_limit_per_minute: int = 20
    chat_ai_timeout_seconds: int = 90

    # Phase 10 GitHub OAuth (user authorization; secrets never exposed to frontend)
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/api/v1/github/callback"
    github_api_base_url: str = "https://api.github.com"
    github_authorize_url: str = "https://github.com/login/oauth/authorize"
    github_token_url: str = "https://github.com/login/oauth/access_token"
    github_oauth_scopes: str = "read:user,repo"
    github_api_timeout_seconds: int = 30
    max_github_source_mb: int = 50
    # Fernet key for encrypting OAuth tokens at rest (url-safe base64 32-byte key)
    token_encryption_key: str = ""

    # Phase 11 Azure DevOps (Microsoft Entra ID OAuth + Azure DevOps REST API)
    azure_devops_client_id: str = ""
    azure_devops_client_secret: str = ""
    azure_devops_tenant_id: str = "common"
    azure_devops_redirect_uri: str = (
        "http://localhost:8000/api/v1/azure-devops/callback"
    )
    # Azure DevOps resource GUID + delegated user_impersonation; offline_access for refresh.
    azure_devops_scopes: str = (
        "499b84ac-1321-427f-aa17-267ca6975798/user_impersonation offline_access"
    )
    azure_devops_authorize_url_template: str = (
        "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
    )
    azure_devops_token_url_template: str = (
        "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    )
    azure_devops_api_base_url: str = "https://dev.azure.com"
    azure_devops_vssps_base_url: str = "https://app.vssps.visualstudio.com"
    azure_devops_api_timeout_seconds: int = 30
    max_azure_devops_source_mb: int = 50
    # Generic ceiling used when provider-specific max is unset (keeps one limit system).
    max_provider_source_mb: int = 50

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        if self.frontend_url and self.frontend_url not in origins:
            origins.append(self.frontend_url)
        return origins

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in {"production", "prod"}

    @property
    def trusted_host_list(self) -> list[str]:
        return [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]

    def azure_authorize_url(self) -> str:
        return self.azure_devops_authorize_url_template.format(
            tenant=self.azure_devops_tenant_id or "common"
        )

    def azure_token_url(self) -> str:
        return self.azure_devops_token_url_template.format(
            tenant=self.azure_devops_tenant_id or "common"
        )

    def validate_production_settings(self) -> None:
        """Raise RuntimeError when production configuration is unsafe."""
        if not self.is_production:
            return
        weak_secrets = {
            "",
            "change-me-in-production",
            "dev-secret",
            "test-secret",
            "secret",
        }
        if self.jwt_secret.strip().lower() in weak_secrets or len(self.jwt_secret) < 32:
            raise RuntimeError(
                "JWT_SECRET must be a strong secret (32+ chars) in production."
            )
        if not self.token_encryption_key.strip() or len(self.token_encryption_key) < 32:
            raise RuntimeError(
                "TOKEN_ENCRYPTION_KEY must be set to a dedicated strong secret in production."
            )
        if self.token_encryption_key.strip() == self.jwt_secret.strip():
            raise RuntimeError(
                "TOKEN_ENCRYPTION_KEY must differ from JWT_SECRET in production."
            )
        if "localhost" in self.frontend_url or "127.0.0.1" in self.frontend_url:
            raise RuntimeError("FRONTEND_URL must not use localhost in production.")
        if any("localhost" in origin or "127.0.0.1" in origin for origin in self.cors_origin_list):
            raise RuntimeError("CORS_ORIGINS must not include localhost in production.")
        if "*" in self.cors_origin_list:
            raise RuntimeError("CORS_ORIGINS must not use '*' with credentials.")
        if not self.refresh_cookie_secure:
            raise RuntimeError("REFRESH_COOKIE_SECURE must be true in production.")
        if self.storage_backend.strip().lower() == "local":
            raise RuntimeError(
                "STORAGE_BACKEND=local is not allowed in production; use s3."
            )
        if self.review_sync_fallback:
            raise RuntimeError(
                "REVIEW_SYNC_FALLBACK must be false in production (use Celery worker)."
            )
        if "localhost" in self.github_redirect_uri or "localhost" in self.azure_devops_redirect_uri:
            raise RuntimeError("OAuth redirect URIs must not use localhost in production.")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production_settings()
    return settings
