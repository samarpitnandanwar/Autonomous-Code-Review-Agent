"""Project ORM model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import (
    DEFAULT_REVIEW_CATEGORIES,
    FindingSeverity,
    ProjectLifecycleStatus,
    ProjectVisibility,
    RepositoryProvider,
)

if TYPE_CHECKING:
    from app.models.organization import Organization, ProjectMember, TeamProjectAccess
    from app.models.project_activity import ProjectActivity
    from app.models.review import Review
    from app.models.user import User


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    repository_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    repository_provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=RepositoryProvider.NONE.value,
        index=True,
    )
    default_branch: Mapped[str] = mapped_column(String(200), nullable=False, default="main")
    primary_language: Mapped[str | None] = mapped_column(String(100), nullable=True)
    github_owner: Mapped[str | None] = mapped_column(String(200), nullable=True)
    github_repo: Mapped[str | None] = mapped_column(String(200), nullable=True)
    github_repo_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    last_analyzed_commit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    azure_organization: Mapped[str | None] = mapped_column(String(200), nullable=True)
    azure_project: Mapped[str | None] = mapped_column(String(200), nullable=True)
    azure_project_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    azure_repository_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    azure_repository_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    owner_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    visibility: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ProjectVisibility.PRIVATE.value,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ProjectLifecycleStatus.ACTIVE.value,
        index=True,
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    default_severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=FindingSeverity.INFO.value,
    )
    enabled_categories: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: list(DEFAULT_REVIEW_CATEGORIES),
    )

    owner: Mapped[User] = relationship("User", back_populates="projects")
    organization: Mapped[Organization] = relationship(
        "Organization",
        back_populates="projects",
    )
    members: Mapped[list[ProjectMember]] = relationship(
        "ProjectMember",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    team_access: Mapped[list[TeamProjectAccess]] = relationship(
        "TeamProjectAccess",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    reviews: Mapped[list[Review]] = relationship(
        "Review",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="desc(Review.created_at)",
    )
    activities: Mapped[list[ProjectActivity]] = relationship(
        "ProjectActivity",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="desc(ProjectActivity.created_at)",
    )
