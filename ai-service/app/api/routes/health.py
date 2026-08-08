"""Health check routes for the AI service."""

from fastapi import APIRouter, Depends

from app.agents.coordinator import AICoordinator
from app.core.config import Settings, get_settings
from app.schemas.health import DependencyHealth, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    coordinator = AICoordinator(settings)
    coordinator_status = coordinator.status()

    openai_dep = DependencyHealth(
        name="openai",
        status="ok" if settings.openai_configured else "degraded",
        detail="API key configured" if settings.openai_configured else "OPENAI_API_KEY not set (expected in local Phase 1)",
    )
    coordinator_dep = DependencyHealth(
        name="ai-coordinator",
        status="ok",
        detail=f"Agents registered: {', '.join(coordinator.agents)}",
    )

    overall = "ok" if settings.openai_configured else "degraded"

    return HealthResponse(
        status=overall,
        service="ai-service",
        version=settings.app_version,
        environment=settings.environment,
        dependencies=[coordinator_dep, openai_dep],
    )


@router.get("/health/live", response_model=HealthResponse)
def liveness(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="ai-service",
        version=settings.app_version,
        environment=settings.environment,
        dependencies=[],
    )


@router.get("/ready")
def ready(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    return AICoordinator(settings).status()
