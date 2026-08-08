"""Authentication API routes."""

from fastapi import APIRouter, Depends, Request, Response, status
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies.auth import (
    clear_refresh_cookie,
    get_auth_service,
    get_client_meta,
    get_current_user,
    get_refresh_token_from_request,
    set_refresh_cookie,
)
from app.core.config import Settings, get_settings
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    UserResponse,
)
from app.schemas.organization import SessionInfoResponse
from app.services.auth import AuthService, AuthTokens

router = APIRouter(prefix="/auth", tags=["auth"])
limiter = Limiter(key_func=get_remote_address)


def _to_auth_response(tokens: AuthTokens) -> AuthResponse:
    return AuthResponse(
        user=UserResponse.model_validate(tokens.user),
        access_token=tokens.access_token,
        token_type="bearer",
        expires_in=tokens.expires_in,
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
async def register(
    request: Request,
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    user = auth_service.register(payload)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=AuthResponse)
@limiter.limit("10/minute")
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    user_agent, ip_address = get_client_meta(request)
    tokens = auth_service.login(payload, user_agent=user_agent, ip_address=ip_address)
    set_refresh_cookie(response, tokens.refresh_token, settings)
    response.headers["X-Refresh-Token"] = tokens.refresh_token
    return _to_auth_response(tokens)


@router.post("/refresh", response_model=AuthResponse)
@limiter.limit("30/minute")
async def refresh(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    refresh_token = get_refresh_token_from_request(request, settings)
    if not refresh_token:
        refresh_token = request.headers.get("X-Refresh-Token")
    user_agent, ip_address = get_client_meta(request)
    tokens = auth_service.refresh(
        refresh_token or "",
        user_agent=user_agent,
        ip_address=ip_address,
    )
    set_refresh_cookie(response, tokens.refresh_token, settings)
    response.headers["X-Refresh-Token"] = tokens.refresh_token
    return _to_auth_response(tokens)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    refresh_token = get_refresh_token_from_request(request, settings)
    if not refresh_token:
        refresh_token = request.headers.get("X-Refresh-Token")
    auth_service.logout(refresh_token)
    clear_refresh_cookie(response, settings)
    return MessageResponse(message="Signed out successfully.")


@router.post("/logout-all", response_model=MessageResponse)
async def logout_all(
    response: Response,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> MessageResponse:
    auth_service.logout_all(current_user)
    clear_refresh_cookie(response, settings)
    return MessageResponse(message="Signed out of all sessions.")


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get("/sessions", response_model=list[SessionInfoResponse])
async def list_sessions(
    request: Request,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> list[SessionInfoResponse]:
    refresh_token = get_refresh_token_from_request(request, settings)
    if not refresh_token:
        refresh_token = request.headers.get("X-Refresh-Token")
    return auth_service.list_sessions(current_user, current_refresh_token=refresh_token)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    auth_service.revoke_session(current_user, session_id)
    return MessageResponse(message="Session revoked.")
