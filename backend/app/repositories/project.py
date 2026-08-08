"""Project repository with RBAC-aware access helpers."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import ProjectLifecycleStatus
from app.models.project import Project
from app.models.review import Review
from app.schemas.project import ALLOWED_SORT_FIELDS
from app.services.authorization import AuthorizationService


class ProjectRepository:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.authz = AuthorizationService(db)

    def create(self, **kwargs) -> Project:
        project = Project(**kwargs)
        self.db.add(project)
        self.db.flush()
        return project

    def get_by_id(self, project_id: UUID) -> Project | None:
        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.reviews).selectinload(Review.findings))
        )
        return self.db.scalar(stmt)

    def get_owned(self, project_id: UUID, owner_id: UUID) -> Project | None:
        """Backward-compatible name: returns project if user can access it."""
        return self.get_accessible(project_id, owner_id)

    def get_accessible(self, project_id: UUID, user_id: UUID) -> Project | None:
        stmt = (
            select(Project)
            .where(
                Project.id == project_id,
                self.authz.accessible_project_filter(user_id),
            )
            .options(selectinload(Project.reviews).selectinload(Review.findings))
        )
        return self.db.scalar(stmt)

    def list_owned(
        self,
        owner_id: UUID,
        *,
        search: str | None = None,
        status: str | None = None,
        provider: str | None = None,
        language: str | None = None,
        sort_by: str = "updated_at",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 20,
        organization_id: UUID | None = None,
    ) -> tuple[list[Project], int]:
        filters = [self.authz.accessible_project_filter(owner_id)]
        if organization_id is not None:
            filters.append(Project.organization_id == organization_id)
        if status:
            filters.append(Project.status == status)
        else:
            filters.append(Project.status == ProjectLifecycleStatus.ACTIVE.value)
        if provider:
            filters.append(Project.repository_provider == provider)
        if language:
            filters.append(Project.primary_language.ilike(language.strip()))
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Project.name.ilike(pattern),
                    Project.repository_url.ilike(pattern),
                )
            )

        sort_field = sort_by if sort_by in ALLOWED_SORT_FIELDS else "updated_at"
        column = getattr(Project, sort_field)
        ordering = desc(column) if sort_dir.lower() != "asc" else asc(column)
        if sort_field == "last_review_at":
            ordering = ordering.nulls_last()

        total = self.db.scalar(select(func.count()).select_from(Project).where(*filters)) or 0
        stmt = (
            select(Project)
            .where(*filters)
            .options(selectinload(Project.reviews))
            .order_by(ordering)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).unique().all())
        return items, total

    def count_owned(self, owner_id: UUID, *, status: str | None = None) -> int:
        filters = [self.authz.accessible_project_filter(owner_id)]
        if status:
            filters.append(Project.status == status)
        else:
            filters.append(Project.status == ProjectLifecycleStatus.ACTIVE.value)
        return (
            self.db.scalar(select(func.count()).select_from(Project).where(*filters)) or 0
        )

    def list_recent(self, owner_id: UUID, *, limit: int = 4) -> list[Project]:
        stmt = (
            select(Project)
            .where(
                self.authz.accessible_project_filter(owner_id),
                Project.status == ProjectLifecycleStatus.ACTIVE.value,
            )
            .options(selectinload(Project.reviews))
            .order_by(Project.updated_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def save(self, project: Project) -> Project:
        self.db.add(project)
        self.db.flush()
        return project

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.flush()
