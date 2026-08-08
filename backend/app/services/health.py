"""Health check service — verifies PostgreSQL, Redis, and AI service."""

from __future__ import annotations

import time
from typing import Any

import httpx
from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.health import DependencyHealth, HealthResponse, ServiceStatus

logger = get_logger(__name__)


class HealthService:
    """Coordinates dependency health probes for the backend."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def check(self) -> HealthResponse:
        dependencies = [
            self._check_postgres(),
            self._check_redis(),
            self._check_ai_service(),
        ]
        overall = self._aggregate_status([dep.status for dep in dependencies])
        return HealthResponse(
            status=overall,
            service="backend",
            version=self.settings.app_version,
            environment=self.settings.environment,
            dependencies=dependencies,
        )

    def _aggregate_status(self, statuses: list[ServiceStatus]) -> ServiceStatus:
        if all(status == "ok" for status in statuses):
            return "ok"
        if any(status == "unavailable" for status in statuses):
            return "degraded"
        return "degraded"

    def _check_postgres(self) -> DependencyHealth:
        started = time.perf_counter()
        try:
            engine = create_engine(
                self.settings.database_url,
                pool_pre_ping=True,
                connect_args={"connect_timeout": 3},
            )
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            latency_ms = (time.perf_counter() - started) * 1000
            return DependencyHealth(
                name="postgres",
                status="ok",
                detail="Connected",
                latency_ms=round(latency_ms, 2),
            )
        except SQLAlchemyError as exc:
            logger.warning("PostgreSQL health check failed: %s", type(exc).__name__)
            return DependencyHealth(
                name="postgres",
                status="unavailable",
                detail="Connection failed",
            )
        except Exception as exc:  # noqa: BLE001 — surface unexpected probe errors safely
            logger.warning("PostgreSQL health check error: %s", type(exc).__name__)
            return DependencyHealth(
                name="postgres",
                status="unavailable",
                detail="Unexpected error",
            )

    def _check_redis(self) -> DependencyHealth:
        started = time.perf_counter()
        client: Redis | None = None
        try:
            client = Redis.from_url(
                self.settings.redis_url,
                socket_connect_timeout=3,
                socket_timeout=3,
                decode_responses=True,
            )
            client.ping()
            latency_ms = (time.perf_counter() - started) * 1000
            return DependencyHealth(
                name="redis",
                status="ok",
                detail="Connected",
                latency_ms=round(latency_ms, 2),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis health check failed: %s", type(exc).__name__)
            return DependencyHealth(
                name="redis",
                status="unavailable",
                detail="Connection failed",
            )
        finally:
            if client is not None:
                try:
                    client.close()
                except Exception:  # noqa: BLE001
                    pass

    def _check_ai_service(self) -> DependencyHealth:
        started = time.perf_counter()
        url = f"{self.settings.ai_service_url.rstrip('/')}/health"
        try:
            with httpx.Client(timeout=3.0) as client:
                response = client.get(url)
                response.raise_for_status()
                payload: dict[str, Any] = response.json()
            latency_ms = (time.perf_counter() - started) * 1000
            ai_status = payload.get("status", "ok")
            return DependencyHealth(
                name="ai-service",
                status="ok" if ai_status == "ok" else "degraded",
                detail=f"Responded with status={ai_status}",
                latency_ms=round(latency_ms, 2),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("AI service health check failed: %s", type(exc).__name__)
            return DependencyHealth(
                name="ai-service",
                status="unavailable",
                detail="Connection failed",
            )
