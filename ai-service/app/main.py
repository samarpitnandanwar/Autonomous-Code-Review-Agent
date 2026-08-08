"""CodeGuardian AI Service — FastAPI entrypoint."""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analyze, chat, health
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger

settings = get_settings()
configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logger.info(
        "Starting %s v%s (%s)",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )
    yield


docs_url = "/docs" if settings.enable_docs and not settings.is_production else None
redoc_url = "/redoc" if settings.enable_docs and not settings.is_production else None

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url=docs_url,
    redoc_url=redoc_url,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-AI-Service-Token"],
)

app.include_router(health.router)
app.include_router(analyze.router)
app.include_router(chat.router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "ai-service",
        "name": "CodeGuardian AI",
        "version": settings.app_version,
        "health": "/health",
    }
