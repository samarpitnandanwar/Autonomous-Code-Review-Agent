"""Health check API routes."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.schemas.health import HealthResponse
from app.services.health import HealthService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return backend health including dependency probes."""
    return HealthService(settings).check()


@router.get("/health/live", response_model=HealthResponse)
def liveness(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Lightweight liveness probe (no dependency checks)."""
    return HealthResponse(
        status="ok",
        service="backend",
        version=settings.app_version,
        environment=settings.environment,
        dependencies=[],
    )


@router.get("/health/ready", response_model=HealthResponse)
def readiness(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Readiness probe — PostgreSQL and Redis must be available (AI may be degraded)."""
    service = HealthService(settings)
    postgres = service._check_postgres()
    redis = service._check_redis()
    ai = service._check_ai_service()
    critical_ok = postgres.status == "ok" and redis.status == "ok"
    return HealthResponse(
        status="ok" if critical_ok else "unavailable",
        service="backend",
        version=settings.app_version,
        environment=settings.environment,
        dependencies=[postgres, redis, ai],
    )
