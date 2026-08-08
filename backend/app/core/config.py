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

    def azure_authorize_url(self) -> str:
        return self.azure_devops_authorize_url_template.format(
            tenant=self.azure_devops_tenant_id or "common"
        )

    def azure_token_url(self) -> str:
        return self.azure_devops_token_url_template.format(
            tenant=self.azure_devops_tenant_id or "common"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
