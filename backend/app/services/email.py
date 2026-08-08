"""Email service abstraction with mock/console/SMTP providers."""

from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings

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
    """Server-side email delivery. Failures are logged and never raise to callers."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def send_invitation(self, payload: InvitationEmailPayload) -> None:
        subject = f"Invitation to join {payload.organization_name} on CodeGuardian"
        body = (
            f"{payload.invited_by_name} invited you to join "
            f"{payload.organization_name} as {payload.role}.\n\n"
            f"Accept: {payload.accept_url}\n"
            f"Expires: {payload.expires_at}\n"
        )
        self._send(payload.to_email, subject, body)

    def send_role_change_notification(self, payload: RoleChangeEmailPayload) -> None:
        subject = f"Your role changed in {payload.organization_name}"
        body = (
            f"{payload.changed_by_name} changed your role in "
            f"{payload.organization_name} to {payload.new_role}.\n"
        )
        self._send(payload.to_email, subject, body)

    def _send(self, to_email: str, subject: str, body: str) -> None:
        provider = (self.settings.email_provider or "mock").strip().lower()
        try:
            if provider == "smtp":
                self._send_smtp(to_email, subject, body)
            elif provider == "console":
                logger.info("email.console to=%s subject=%s", to_email, subject)
            else:
                # mock / default — never log invitation tokens or secrets
                logger.info("email.mock queued to=%s subject=%s", to_email, subject)
        except Exception:  # noqa: BLE001
            logger.exception("email.delivery_failed to=%s", to_email)

    def _send_smtp(self, to_email: str, subject: str, body: str) -> None:
        if not self.settings.smtp_host:
            raise RuntimeError("SMTP_HOST is required when EMAIL_PROVIDER=smtp.")
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self.settings.smtp_from_email
        message["To"] = to_email
        message.set_content(body)

        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as smtp:
            if self.settings.smtp_use_tls:
                smtp.starttls()
            if self.settings.smtp_username:
                smtp.login(self.settings.smtp_username, self.settings.smtp_password)
            smtp.send_message(message)
        logger.info("email.smtp_sent to=%s", to_email)


def get_email_service() -> EmailService:
    return EmailService()
