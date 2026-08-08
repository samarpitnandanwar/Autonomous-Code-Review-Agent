"""Authorized chat context builder for the developer assistant."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.project import Project
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.models.user import User
from app.repositories.project import ProjectRepository
from app.services.authorization import AuthorizationService
from app.repositories.review import ReviewRepository
from app.services.review_source import ReviewSourceStorage


class ChatContextBuilder:
    """Build bounded, ownership-validated context for AI chat."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self.projects = ProjectRepository(db)
        self.reviews = ReviewRepository(db)
        self.authz = AuthorizationService(db)
        self.source_store = ReviewSourceStorage()

    def resolve_owned_project(self, owner: User, project_id: UUID | None) -> Project | None:
        if project_id is None:
            return None
        project = self.projects.get_owned(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found.")
        return project

    def resolve_owned_review(self, owner: User, review_id: UUID | None) -> Review | None:
        if review_id is None:
            return None
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        return review

    def resolve_owned_finding(
        self,
        owner: User,
        finding_id: UUID | None,
        *,
        review: Review | None = None,
    ) -> ReviewFinding | None:
        if finding_id is None:
            return None
        if review is not None:
            for finding in review.findings:
                if finding.id == finding_id:
                    return finding
            raise NotFoundError("Finding not found.")

        from sqlalchemy import select

        from app.models.project import Project
        from app.models.review import Review as ReviewModel

        stmt = (
            select(ReviewFinding)
            .join(ReviewModel, ReviewModel.id == ReviewFinding.review_id)
            .join(Project, Project.id == ReviewModel.project_id)
            .where(
                ReviewFinding.id == finding_id,
                self.authz.accessible_project_filter(owner.id),
            )
        )
        finding = self.db.scalar(stmt)
        if finding is None:
            raise NotFoundError("Finding not found.")
        return finding

    def build(
        self,
        owner: User,
        *,
        project_id: UUID | None = None,
        review_id: UUID | None = None,
        finding_id: UUID | None = None,
    ) -> dict[str, Any]:
        review = self.resolve_owned_review(owner, review_id)
        project = self.resolve_owned_project(owner, project_id)
        if review is not None:
            if project is None:
                project = review.project
            elif project.id != review.project_id:
                raise ValidationAppError("Review does not belong to the selected project.")
        finding = self.resolve_owned_finding(owner, finding_id, review=review)
        if finding is not None:
            if review is None:
                review = self.resolve_owned_review(owner, finding.review_id)
            elif finding.review_id != review.id:
                raise ValidationAppError("Finding does not belong to the selected review.")
            if project is None and review is not None:
                project = review.project

        context: dict[str, Any] = {
            "project": None,
            "review": None,
            "finding": None,
            "related_findings": [],
            "source_excerpts": [],
            "limits": {
                "max_files": self.settings.max_chat_context_files,
                "max_chars": self.settings.max_chat_context_chars,
            },
        }

        char_budget = self.settings.max_chat_context_chars
        used = 0

        if project is not None:
            latest = None
            for item in project.reviews or []:
                if item.status in {"completed", "partial"}:
                    latest = item
                    break
            project_block = {
                "id": str(project.id),
                "name": project.name,
                "description": (project.description or "")[:500],
                "primary_language": project.primary_language,
                "default_branch": project.default_branch,
                "repository_provider": project.repository_provider,
                "status": project.status,
                "last_review_at": project.last_review_at.isoformat()
                if project.last_review_at
                else None,
                "quality_score": latest.quality_score if latest else None,
                "security_score": latest.security_score if latest else None,
                "open_issues": (
                    (latest.critical_count + latest.high_count + latest.medium_count)
                    if latest
                    else 0
                ),
                "total_reviews": len(project.reviews or []),
            }
            used += _estimate_chars(project_block)
            context["project"] = project_block

        if review is not None:
            review_block = {
                "id": str(review.id),
                "status": review.status,
                "branch": review.branch,
                "quality_score": review.quality_score,
                "security_score": review.security_score,
                "reliability_score": review.reliability_score,
                "performance_score": review.performance_score,
                "architecture_score": review.architecture_score,
                "maintainability_score": review.maintainability_score,
                "testing_score": review.testing_score,
                "critical_count": review.critical_count,
                "high_count": review.high_count,
                "medium_count": review.medium_count,
                "low_count": review.low_count,
                "info_count": review.info_count,
                "ai_analysis_available": bool(review.ai_analysis_available),
                "progress_message": review.progress_message,
            }
            used += _estimate_chars(review_block)
            context["review"] = review_block

        if finding is not None:
            finding_block = {
                "id": str(finding.id),
                "title": finding.title,
                "severity": finding.severity,
                "category": finding.category,
                "rule_id": finding.rule_id,
                "file_path": finding.file_path,
                "line_number": finding.line_number,
                "end_line": finding.end_line,
                "description": finding.description,
                "why_it_matters": finding.why_it_matters,
                "recommendation": finding.recommendation,
                "confidence": finding.confidence,
                "source": finding.source,
                "suggested_code": finding.suggested_code,
            }
            used += _estimate_chars(finding_block)
            context["finding"] = finding_block

            if review is not None and used < char_budget:
                excerpt = self._source_excerpt(
                    review,
                    finding.file_path,
                    finding.line_number,
                    finding.end_line,
                )
                if excerpt:
                    used += len(excerpt.get("content", ""))
                    context["source_excerpts"].append(excerpt)

        if review is not None and used < char_budget:
            related = []
            for item in review.findings:
                if finding is not None and item.id == finding.id:
                    continue
                related.append(
                    {
                        "id": str(item.id),
                        "title": item.title,
                        "severity": item.severity,
                        "category": item.category,
                        "file_path": item.file_path,
                        "line_number": item.line_number,
                        "confidence": item.confidence,
                        "source": item.source,
                    }
                )
                if len(related) >= 12:
                    break
            used += _estimate_chars(related)
            context["related_findings"] = related

        # Trim source excerpts if over budget
        while used > char_budget and context["source_excerpts"]:
            removed = context["source_excerpts"].pop()
            used -= len(removed.get("content", ""))

        context["char_estimate"] = used
        return context

    def _source_excerpt(
        self,
        review: Review,
        file_path: str,
        line_number: int | None,
        end_line: int | None,
    ) -> dict[str, Any] | None:
        try:
            raw = self.source_store.get_file(
                str(review.project_id),
                str(review.id),
                file_path,
            )
        except Exception:  # noqa: BLE001
            return None
        max_bytes = min(
            self.settings.max_chat_source_file_size,
            self.settings.max_review_file_size,
        )
        if len(raw) > max_bytes:
            raw = raw[:max_bytes]
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("utf-8", errors="replace")

        lines = text.splitlines()
        if line_number and line_number > 0:
            start = max(1, line_number - 20)
            end = min(len(lines), (end_line or line_number) + 20)
            snippet = "\n".join(lines[start - 1 : end])
            return {
                "path": file_path,
                "start_line": start,
                "end_line": end,
                "content": snippet[:8000],
            }
        return {
            "path": file_path,
            "start_line": 1,
            "end_line": min(len(lines), 120),
            "content": "\n".join(lines[:120])[:8000],
        }


def _estimate_chars(value: Any) -> int:
    return len(str(value))
