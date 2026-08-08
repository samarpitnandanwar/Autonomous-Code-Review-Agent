"""Azure DevOps OAuth connection ORM model.

One OAuth identity per CodeGuardian user. Organizations are listed dynamically
from the Azure DevOps API so multiple orgs can be used without schema rewrites.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class AzureDevOpsConnection(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "azure_devops_connections"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_azure_devops_connections_user_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Azure DevOps / Entra subject identifiers (not organization-locked).
    ado_subject_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    # Optional preferred / last-used organization (extensible for multi-org UX).
    organization: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)
    organization_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    access_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scopes: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship("User", back_populates="azure_devops_connection")
