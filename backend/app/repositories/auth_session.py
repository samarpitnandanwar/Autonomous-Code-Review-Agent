"""Auth session data-access repository."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.auth_session import AuthSession


class AuthSessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None,
        ip_address: str | None,
    ) -> AuthSession:
        session = AuthSession(
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_by_token_hash(self, token_hash: str) -> AuthSession | None:
        stmt = select(AuthSession).where(AuthSession.refresh_token_hash == token_hash)
        return self.db.scalar(stmt)

    def revoke(self, session: AuthSession, *, replaced_by: UUID | None = None) -> AuthSession:
        session.revoked_at = datetime.now(UTC)
        if replaced_by is not None:
            session.replaced_by_session_id = replaced_by
        self.db.add(session)
        self.db.flush()
        return session

    def revoke_all_for_user(self, user_id: UUID) -> int:
        stmt = (
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        result = self.db.execute(stmt)
        self.db.flush()
        return result.rowcount or 0

    def list_active_for_user(self, user_id: UUID) -> list[AuthSession]:
        stmt = (
            select(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > datetime.now(UTC),
            )
            .order_by(AuthSession.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_for_user(self, session_id: UUID, user_id: UUID) -> AuthSession | None:
        stmt = select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user_id,
        )
        return self.db.scalar(stmt)
