"""Health schemas for the AI service."""

from typing import Literal

from pydantic import BaseModel, Field

ServiceStatus = Literal["ok", "degraded", "unavailable"]


class DependencyHealth(BaseModel):
    name: str
    status: ServiceStatus
    detail: str | None = None


class HealthResponse(BaseModel):
    status: ServiceStatus
    service: str
    version: str
    environment: str
    dependencies: list[DependencyHealth] = Field(default_factory=list)
