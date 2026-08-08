"""Review ORM model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ReviewStatus

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.review_finding import ReviewFinding


class Review(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reviews"

    project_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ReviewStatus.QUEUED.value,
        index=True,
    )
    branch: Mapped[str] = mapped_column(String(200), nullable=False, default="main")
    commit_sha: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    source_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    repository_full_name: Mapped[str | None] = mapped_column(String(400), nullable=True)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    security_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    reliability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    performance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    architecture_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    maintainability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    testing_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    critical_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    high_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    medium_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    info_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_categories: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    language_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    source_storage_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_file_manifest: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    ai_analysis_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    celery_task_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="reviews")
    findings: Mapped[list[ReviewFinding]] = relationship(
        "ReviewFinding",
        back_populates="review",
        cascade="all, delete-orphan",
        order_by="ReviewFinding.created_at",
    )

    @property
    def findings_count(self) -> int:
        return (
            self.critical_count
            + self.high_count
            + self.medium_count
            + self.low_count
            + self.info_count
        )
