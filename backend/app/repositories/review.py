"""Review repository."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import FindingSeverity, ReviewStatus
from app.models.project import Project
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.services.authorization import AuthorizationService


class ReviewRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.authz = AuthorizationService(db)

    def create(self, **kwargs) -> Review:
        review = Review(**kwargs)
        self.db.add(review)
        self.db.flush()
        return review

    def add_finding(self, **kwargs) -> ReviewFinding:
        finding = ReviewFinding(**kwargs)
        self.db.add(finding)
        self.db.flush()
        return finding

    def get_owned(self, review_id: UUID, owner_id: UUID) -> Review | None:
        stmt = (
            select(Review)
            .join(Project, Project.id == Review.project_id)
            .where(
                Review.id == review_id,
                self.authz.accessible_project_filter(owner_id),
            )
            .options(
                selectinload(Review.project),
                selectinload(Review.findings),
            )
        )
        return self.db.scalar(stmt)

    def list_for_owner(
        self,
        owner_id: UUID,
        *,
        project_id: UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Review], int]:
        filters = [self.authz.accessible_project_filter(owner_id)]
        if project_id is not None:
            filters.append(Review.project_id == project_id)
        if status:
            filters.append(Review.status == status)

        count_stmt = (
            select(func.count())
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
        )
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(Review)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .options(selectinload(Review.project), selectinload(Review.findings))
            .order_by(Review.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).unique().all()), total

    def count_for_owner(self, owner_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(self.authz.accessible_project_filter(owner_id))
        )
        return self.db.scalar(stmt) or 0

    def sum_critical_for_owner(self, owner_id: UUID) -> int:
        stmt = (
            select(func.coalesce(func.sum(Review.critical_count), 0))
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Review.status.in_(
                    [ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]
                ),
            )
        )
        return int(self.db.scalar(stmt) or 0)

    def average_quality_for_owner(self, owner_id: UUID) -> float | None:
        stmt = (
            select(func.avg(Review.quality_score))
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Review.status.in_(
                    [ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]
                ),
                Review.quality_score.is_not(None),
            )
        )
        value = self.db.scalar(stmt)
        return round(float(value), 2) if value is not None else None

    def quality_trend(self, owner_id: UUID, *, days: int = 7) -> list[tuple[str, float]]:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        stmt = (
            select(
                func.date_trunc("day", Review.completed_at).label("day"),
                func.avg(Review.quality_score),
            )
            .join(Project, Project.id == Review.project_id)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Review.status.in_(
                    [ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]
                ),
                Review.quality_score.is_not(None),
                Review.completed_at.is_not(None),
                Review.completed_at >= since,
            )
            .group_by("day")
            .order_by("day")
        )
        rows = self.db.execute(stmt).all()
        return [
            (row[0].date().isoformat() if hasattr(row[0], "date") else str(row[0])[:10], round(float(row[1]), 2))
            for row in rows
            if row[0] is not None and row[1] is not None
        ]

    def review_activity(self, owner_id: UUID, *, days: int = 7) -> list[tuple[str, int]]:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        stmt = (
            select(
                func.date_trunc("day", Review.created_at).label("day"),
                func.count(Review.id),
            )
            .join(Project, Project.id == Review.project_id)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Review.created_at >= since,
            )
            .group_by("day")
            .order_by("day")
        )
        rows = self.db.execute(stmt).all()
        return [
            (row[0].date().isoformat() if hasattr(row[0], "date") else str(row[0])[:10], int(row[1]))
            for row in rows
            if row[0] is not None
        ]

    def issue_distribution(self, owner_id: UUID) -> list[tuple[str, int]]:
        stmt = (
            select(ReviewFinding.category, func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Review.status.in_(
                    [ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]
                ),
            )
            .group_by(ReviewFinding.category)
            .order_by(func.count(ReviewFinding.id).desc())
        )
        return [(str(row[0]), int(row[1])) for row in self.db.execute(stmt).all()]

    def list_findings_for_project(
        self,
        owner_id: UUID,
        project_id: UUID,
        *,
        severity: str | None = None,
        category: str | None = None,
        file_path: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ReviewFinding], int]:
        filters = [
            self.authz.accessible_project_filter(owner_id),
            Review.project_id == project_id,
        ]
        if severity:
            filters.append(ReviewFinding.severity == severity)
        if category:
            filters.append(ReviewFinding.category == category)
        if file_path:
            filters.append(ReviewFinding.file_path.ilike(f"%{file_path.strip()}%"))

        count_stmt = (
            select(func.count())
            .select_from(ReviewFinding)
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
        )
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(ReviewFinding)
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .order_by(ReviewFinding.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).all()), total

    def list_activity(self, owner_id: UUID, *, limit: int = 8) -> list[Review]:
        stmt = (
            select(Review)
            .join(Project, Project.id == Review.project_id)
            .where(self.authz.accessible_project_filter(owner_id))
            .options(selectinload(Review.project))
            .order_by(Review.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())
