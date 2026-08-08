"""Project activity repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.project_activity import ProjectActivity


class ProjectActivityRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        project_id: UUID,
        actor_id: UUID | None,
        action: str,
        metadata: dict[str, Any] | None = None,
    ) -> ProjectActivity:
        activity = ProjectActivity(
            project_id=project_id,
            actor_id=actor_id,
            action=action,
            metadata_json=metadata or {},
        )
        self.db.add(activity)
        self.db.flush()
        return activity

    def list_for_project(
        self,
        project_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ProjectActivity], int]:
        filters = [ProjectActivity.project_id == project_id]
        total = (
            self.db.scalar(
                select(func.count()).select_from(ProjectActivity).where(*filters)
            )
            or 0
        )
        stmt = (
            select(ProjectActivity)
            .where(*filters)
            .order_by(ProjectActivity.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).all()), total
