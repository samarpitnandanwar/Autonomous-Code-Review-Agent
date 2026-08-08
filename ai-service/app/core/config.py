"""AI service configuration."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CodeGuardian AI Service"
    app_version: str = "0.1.0"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8001

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    backend_url: str = "http://backend:8000"
    cors_origins: str = "http://localhost:3000,http://frontend:3000,http://backend:8000"
    ai_service_token: str = ""
    enable_docs: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def openai_configured(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and not settings.ai_service_token.strip():
        raise RuntimeError("AI_SERVICE_TOKEN must be set in production.")
    return settings
