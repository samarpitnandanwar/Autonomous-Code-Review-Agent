"""Health check response schemas."""

from typing import Literal

from pydantic import BaseModel, Field


ServiceStatus = Literal["ok", "degraded", "unavailable"]


class DependencyHealth(BaseModel):
    name: str
    status: ServiceStatus
    detail: str | None = None
    latency_ms: float | None = None


class HealthResponse(BaseModel):
    status: ServiceStatus = Field(description="Overall service health")
    service: str
    version: str
    environment: str
    dependencies: list[DependencyHealth] = Field(default_factory=list)
