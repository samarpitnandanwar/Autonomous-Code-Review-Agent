"""Authentication business logic."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, AuthorizationError, ConflictError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import User
from app.repositories.auth_session import AuthSessionRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.organization import OrganizationService


@dataclass(slots=True)
class AuthTokens:
    access_token: str
    refresh_token: str
    expires_in: int
    user: User


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.users = UserRepository(db)
        self.sessions = AuthSessionRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        existing = self.users.get_by_email(payload.email)
        if existing is not None:
            raise ConflictError(
                "An account with this email already exists.",
                code="email_exists",
            )

        user = self.users.create(
            email=payload.email,
            password_hash=hash_password(payload.password),
            first_name=payload.first_name,
            last_name=payload.last_name,
        )
        self.db.flush()
        OrganizationService(self.db).ensure_personal_organization(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(
        self,
        payload: LoginRequest,
        *,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthTokens:
        user = self.users.get_by_email(payload.email)
        if user is None or not user.is_active:
            raise AuthenticationError()
        if not verify_password(payload.password, user.password_hash):
            raise AuthenticationError()

        user.last_login_at = datetime.now(UTC)
        self.users.save(user)
        tokens = self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)
        self.db.commit()
        self.db.refresh(user)
        return tokens

    def refresh(
        self,
        refresh_token: str,
        *,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthTokens:
        if not refresh_token:
            raise AuthorizationError("Session expired. Please sign in again.")

        token_hash = hash_refresh_token(refresh_token)
        session = self.sessions.get_by_token_hash(token_hash)
        if session is None or not session.is_active:
            raise AuthorizationError("Session expired. Please sign in again.")

        user = self.users.get_by_id(session.user_id)
        if user is None or not user.is_active:
            raise AuthorizationError("Session expired. Please sign in again.")

        # Rotate refresh token
        self.sessions.revoke(session)
        tokens = self._issue_tokens(
            user,
            user_agent=user_agent,
            ip_address=ip_address,
            replaced_session_id=session.id,
        )
        # Link old session to replacement after create
        if tokens:
            new_session = self.sessions.get_by_token_hash(hash_refresh_token(tokens.refresh_token))
            if new_session is not None:
                session.replaced_by_session_id = new_session.id
                self.db.add(session)

        self.db.commit()
        self.db.refresh(user)
        return tokens

    def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        token_hash = hash_refresh_token(refresh_token)
        session = self.sessions.get_by_token_hash(token_hash)
        if session is not None and session.revoked_at is None:
            self.sessions.revoke(session)
            self.db.commit()

    def logout_all(self, user: User) -> int:
        count = self.sessions.revoke_all_for_user(user.id)
        self.db.commit()
        return count

    def list_sessions(self, user: User, *, current_refresh_token: str | None = None):
        from app.schemas.organization import SessionInfoResponse

        current_hash = (
            hash_refresh_token(current_refresh_token) if current_refresh_token else None
        )
        sessions = self.sessions.list_active_for_user(user.id)
        return [
            SessionInfoResponse(
                id=session.id,
                user_agent=session.user_agent,
                ip_address=session.ip_address,
                created_at=session.created_at,
                last_used_at=session.updated_at,
                is_current=bool(current_hash and session.refresh_token_hash == current_hash),
            )
            for session in sessions
        ]

    def revoke_session(self, user: User, session_id) -> None:
        from uuid import UUID

        from app.core.exceptions import NotFoundError

        session = self.sessions.get_for_user(UUID(str(session_id)), user.id)
        if session is None or session.revoked_at is not None:
            raise NotFoundError("Session not found.")
        self.sessions.revoke(session)
        self.db.commit()

    def _issue_tokens(
        self,
        user: User,
        *,
        user_agent: str | None,
        ip_address: str | None,
        replaced_session_id=None,
    ) -> AuthTokens:
        refresh_token = generate_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=self.settings.refresh_token_expire_days)
        self.sessions.create(
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(refresh_token),
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        access_token = create_access_token(subject=user.id, settings=self.settings)
        return AuthTokens(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.settings.access_token_expire_minutes * 60,
            user=user,
        )
