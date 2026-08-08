"""Email service abstraction (Phase 12: mock/log only)."""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger("codeguardian.email")


@dataclass(frozen=True)
class InvitationEmailPayload:
    to_email: str
    organization_name: str
    invited_by_name: str
    role: str
    accept_url: str
    expires_at: str


@dataclass(frozen=True)
class RoleChangeEmailPayload:
    to_email: str
    organization_name: str
    new_role: str
    changed_by_name: str


class EmailService:
    """Development-safe email delivery. Production SMTP belongs in Phase 13."""

    def send_invitation(self, payload: InvitationEmailPayload) -> None:
        # Do not log invitation tokens or raw secrets.
        logger.info(
            "email.invitation queued to=%s org=%s role=%s expires_at=%s",
            payload.to_email,
            payload.organization_name,
            payload.role,
            payload.expires_at,
        )

    def send_role_change_notification(self, payload: RoleChangeEmailPayload) -> None:
        logger.info(
            "email.role_change queued to=%s org=%s new_role=%s",
            payload.to_email,
            payload.organization_name,
            payload.new_role,
        )


def get_email_service() -> EmailService:
    return EmailService()
