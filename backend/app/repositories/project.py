"""Project repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.enums import ProjectLifecycleStatus
from app.models.project import Project
from app.models.review import Review


class ProjectRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, **kwargs) -> Project:
        project = Project(**kwargs)
        self.db.add(project)
        self.db.flush()
        return project

    def get_owned(self, project_id: UUID, owner_id: UUID) -> Project | None:
        stmt = (
            select(Project)
            .where(Project.id == project_id, Project.owner_id == owner_id)
            .options(selectinload(Project.reviews).selectinload(Review.findings))
        )
        return self.db.scalar(stmt)

    def list_owned(
        self,
        owner_id: UUID,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Project], int]:
        filters = [
            Project.owner_id == owner_id,
            Project.status == ProjectLifecycleStatus.ACTIVE.value,
        ]
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(
                or_(
                    Project.name.ilike(pattern),
                    Project.repository_url.ilike(pattern),
                    Project.primary_language.ilike(pattern),
                )
            )

        total = self.db.scalar(select(func.count()).select_from(Project).where(*filters)) or 0
        stmt = (
            select(Project)
            .where(*filters)
            .options(selectinload(Project.reviews))
            .order_by(Project.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).unique().all())
        return items, total

    def count_owned(self, owner_id: UUID) -> int:
        return (
            self.db.scalar(
                select(func.count()).select_from(Project).where(
                    Project.owner_id == owner_id,
                    Project.status == ProjectLifecycleStatus.ACTIVE.value,
                )
            )
            or 0
        )

    def list_recent(self, owner_id: UUID, *, limit: int = 4) -> list[Project]:
        stmt = (
            select(Project)
            .where(
                Project.owner_id == owner_id,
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
