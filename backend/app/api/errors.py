"""Global exception handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.exceptions import (
    AppError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationAppError,
)
from app.core.logging import get_logger
from app.services.azure_devops_client import AzureDevOpsAPIError
from app.services.github_client import GitHubAPIError

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AuthenticationError)
    async def authentication_error_handler(
        _request: Request,
        exc: AuthenticationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(AuthorizationError)
    async def authorization_error_handler(
        _request: Request,
        exc: AuthorizationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(ConflictError)
    async def conflict_error_handler(
        _request: Request,
        exc: ConflictError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(ValidationAppError)
    async def validation_error_handler(
        _request: Request,
        exc: ValidationAppError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(NotFoundError)
    async def not_found_error_handler(
        _request: Request,
        exc: NotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(GitHubAPIError)
    async def github_api_error_handler(
        _request: Request,
        exc: GitHubAPIError,
    ) -> JSONResponse:
        status = getattr(exc, "status_code", 400) or 400
        if status < 400 or status > 599:
            status = 400
        return JSONResponse(
            status_code=status,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(AzureDevOpsAPIError)
    async def azure_devops_api_error_handler(
        _request: Request,
        exc: AzureDevOpsAPIError,
    ) -> JSONResponse:
        status = getattr(exc, "status_code", 400) or 400
        if status < 400 or status > 599:
            status = 400
        return JSONResponse(
            status_code=status,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(
        _request: Request,
        _exc: RateLimitExceeded,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Too many requests. Please try again shortly.",
                "code": "rate_limited",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.exception(
            "Unhandled error request_id=%s type=%s",
            request_id,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Something went wrong. Please try again.",
                "code": "internal_error",
            },
        )
