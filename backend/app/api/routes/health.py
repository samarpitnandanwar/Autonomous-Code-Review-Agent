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
