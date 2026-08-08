"""Review pipeline orchestration executed by the worker."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ValidationAppError
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.enums import (
    FindingSeverity,
    ProjectActivityAction,
    RepositoryProvider,
    ReviewStatus,
)
from app.models.project import Project
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.repositories.activity import ProjectActivityRepository
from app.review_engine.ai_client import call_ai_analysis
from app.review_engine.chunking import build_ai_chunks
from app.review_engine.discovery import discover_files
from app.review_engine.findings import NormalizedFinding, deduplicate_findings
from app.review_engine.languages import summarize_languages
from app.review_engine.scoring import calculate_quality_scores, count_by_severity
from app.review_engine.static_analysis import run_static_analyzers
from app.review_engine.workspace import Workspace, create_workspace_from_storage_key
from app.services.review_source import ReviewSourceStorage
from app.storage import get_storage_backend
from sqlalchemy import select

logger = get_logger(__name__)


def _set_status(
    db: Session,
    review: Review,
    status: ReviewStatus,
    *,
    message: str | None = None,
) -> None:
    review.status = status.value
    if message is not None:
        review.progress_message = message
    db.add(review)
    db.commit()
    db.refresh(review)
    logger.info(
        "review_status_changed review_id=%s project_id=%s status=%s",
        review.id,
        review.project_id,
        status.value,
    )


def _is_cancelled(db: Session, review_id: UUID) -> bool:
    status = db.scalar(select(Review.status).where(Review.id == review_id))
    return status == ReviewStatus.CANCELLED.value


def _latest_upload_key(project_id: UUID) -> str | None:
    storage = get_storage_backend()
    prefix = f"projects/{project_id}/uploads/"
    # LocalStorageBackend: scan directory.
    root = Path(storage.root) / "projects" / str(project_id) / "uploads"  # type: ignore[attr-defined]
    if not root.exists():
        return None
    files = sorted(root.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None
    return f"projects/{project_id}/uploads/{files[0].name}"


def _persist_findings(db: Session, review: Review, findings: list[NormalizedFinding]) -> None:
    for finding in findings:
        db.add(
            ReviewFinding(
                review_id=review.id,
                file_path=finding.file_path,
                line_number=finding.line_number,
                end_line=finding.end_line,
                severity=finding.severity,
                category=finding.category,
                rule_id=finding.rule_id,
                title=finding.title[:300],
                description=finding.description,
                why_it_matters=finding.why_it_matters,
                recommendation=finding.recommendation,
                original_code=finding.original_code,
                suggested_code=finding.suggested_code,
                confidence=finding.confidence,
                source=finding.source,
            )
        )


def run_review_pipeline(review_id: str) -> None:
    db = SessionLocal()
    workspace: Workspace | None = None
    try:
        review = db.scalar(
            select(Review)
            .where(Review.id == UUID(review_id))
            .options(selectinload(Review.project), selectinload(Review.findings))
        )
        if review is None:
            logger.warning("review_missing review_id=%s", review_id)
            return
        if review.status == ReviewStatus.CANCELLED.value:
            return

        project: Project = review.project
        review.started_at = datetime.now(UTC)
        review.error_message = None
        _set_status(db, review, ReviewStatus.PREPARING, message="Preparing source workspace")

        if _is_cancelled(db, review.id):
            return

        storage_key: str | None = None
        if project.repository_provider == RepositoryProvider.UPLOAD.value:
            storage_key = _latest_upload_key(project.id)
            if not storage_key:
                raise ValidationAppError(
                    "No uploaded source archive found for this project. Upload a ZIP first."
                )
            review.source_provider = review.source_provider or "upload"
        elif project.repository_provider == RepositoryProvider.GITHUB.value:
            if not review.commit_sha:
                raise ValidationAppError(
                    "GitHub review is missing a pinned commit SHA."
                )
            from app.services.github_service import GitHubService

            github = GitHubService(db)
            storage_key = github.download_source_for_review(
                project.owner_id,
                project,
                commit_sha=review.commit_sha,
                review_id=review.id,
            )
            review.source_provider = "github"
            if project.github_owner and project.github_repo:
                review.repository_full_name = (
                    f"{project.github_owner}/{project.github_repo}"
                )
        elif project.repository_provider == RepositoryProvider.AZURE_DEVOPS.value:
            if not review.commit_sha:
                raise ValidationAppError(
                    "Azure DevOps review is missing a pinned commit SHA."
                )
            from app.services.azure_devops_service import AzureDevOpsService

            azure = AzureDevOpsService(db)
            storage_key = azure.download_source_for_review(
                project.owner_id,
                project,
                commit_sha=review.commit_sha,
                review_id=review.id,
            )
            review.source_provider = "azure_devops"
            if project.azure_organization and project.azure_repository_name:
                project_part = project.azure_project or ""
                review.repository_full_name = (
                    f"{project.azure_organization}/{project_part}/{project.azure_repository_name}"
                )
        else:
            raise ValidationAppError(
                "This project source provider cannot be reviewed yet."
            )

        review.source_storage_key = storage_key
        db.add(review)
        db.commit()

        workspace = create_workspace_from_storage_key(storage_key)
        if _is_cancelled(db, review.id):
            return

        _set_status(db, review, ReviewStatus.SCANNING, message="Discovering files and languages")
        files = discover_files(workspace.source_root)
        if not files:
            raise ValidationAppError("No analyzable source files were found in the archive.")

        languages = summarize_languages(files)
        review.language_summary = {
            "languages": [
                {
                    "language": item.language,
                    "file_count": item.file_count,
                    "total_lines": item.total_lines,
                }
                for item in languages
            ],
            "file_count": len(files),
        }
        if review.commit_sha and project.repository_provider in {
            RepositoryProvider.GITHUB.value,
            RepositoryProvider.AZURE_DEVOPS.value,
        }:
            project.last_analyzed_commit = review.commit_sha
            db.add(project)
        db.add(review)
        db.commit()

        logger.info(
            "analyzer_started review_id=%s files=%s",
            review.id,
            len(files),
        )
        static_findings, unavailable = run_static_analyzers(files, workspace.source_root)
        logger.info(
            "analyzer_completed review_id=%s findings=%s unavailable=%s",
            review.id,
            len(static_findings),
            unavailable,
        )

        if _is_cancelled(db, review.id):
            return

        _set_status(db, review, ReviewStatus.ANALYZING, message="Running AI analysis")
        preferred = {finding.file_path for finding in static_findings}
        chunks = build_ai_chunks(files, preferred_paths=preferred)
        categories = review.selected_categories or []
        logger.info("ai_request_started review_id=%s chunks=%s", review.id, len(chunks))
        ai_findings, ai_available, ai_error = call_ai_analysis(
            review_id=str(review.id),
            project_id=str(project.id),
            categories=list(categories),
            chunks=chunks,
            static_findings=static_findings,
        )
        logger.info(
            "ai_request_completed review_id=%s available=%s findings=%s",
            review.id,
            ai_available,
            len(ai_findings),
        )
        review.ai_analysis_available = ai_available

        if _is_cancelled(db, review.id):
            return

        _set_status(db, review, ReviewStatus.AGGREGATING, message="Aggregating findings")
        merged = deduplicate_findings([*static_findings, *ai_findings])
        # Validate file paths exist in workspace
        valid: list[NormalizedFinding] = []
        for finding in merged:
            candidate = workspace.source_root / finding.file_path
            if not candidate.exists():
                logger.info(
                    "discarded_invalid_finding review_id=%s path=%s",
                    review.id,
                    finding.file_path,
                )
                continue
            if finding.line_number is not None:
                try:
                    line_count = len(
                        candidate.read_text(encoding="utf-8", errors="ignore").splitlines()
                    )
                except OSError:
                    line_count = 0
                if finding.line_number < 1 or (
                    line_count and finding.line_number > line_count
                ):
                    finding.line_number = min(max(finding.line_number, 1), max(line_count, 1))
            if finding.severity not in {item.value for item in FindingSeverity}:
                continue
            if finding.confidence is not None:
                finding.confidence = max(0.0, min(1.0, float(finding.confidence)))
            valid.append(finding)

        scores = calculate_quality_scores(valid)
        counts = count_by_severity(valid)

        # Persist reviewable source before workspace cleanup so the UI never
        # depends on temporary worker directories.
        source_store = ReviewSourceStorage()
        review.source_file_manifest = source_store.snapshot_discovered_files(
            project_id=str(project.id),
            review_id=str(review.id),
            files=files,
        )

        # Clear previous findings if any (should be empty for new reviews)
        for existing in list(review.findings):
            db.delete(existing)
        _persist_findings(db, review, valid)

        review.quality_score = scores.overall_score
        review.security_score = scores.security_score
        review.reliability_score = scores.reliability_score
        review.performance_score = scores.performance_score
        review.architecture_score = scores.architecture_score
        review.maintainability_score = scores.maintainability_score
        review.testing_score = scores.testing_score
        review.critical_count = counts["CRITICAL"]
        review.high_count = counts["HIGH"]
        review.medium_count = counts["MEDIUM"]
        review.low_count = counts["LOW"]
        review.info_count = counts["INFO"]
        review.completed_at = datetime.now(UTC)
        project.last_review_at = review.completed_at

        final_status = ReviewStatus.COMPLETED if ai_available else ReviewStatus.PARTIAL
        review.status = final_status.value
        review.progress_message = (
            "Review completed"
            if ai_available
            else (ai_error or "Completed with static analysis only (AI unavailable)")
        )
        if not ai_available:
            review.error_message = None  # partial is not a hard failure
        db.add(review)
        db.add(project)
        ProjectActivityRepository(db).create(
            project_id=project.id,
            actor_id=project.owner_id,
            action=ProjectActivityAction.REVIEW_COMPLETED.value,
            metadata={
                "review_id": str(review.id),
                "status": final_status.value,
                "findings": len(valid),
                "ai_available": ai_available,
            },
        )
        db.commit()
        logger.info(
            "review_completed review_id=%s status=%s findings=%s",
            review.id,
            final_status.value,
            len(valid),
        )
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        review = db.scalar(select(Review).where(Review.id == UUID(review_id)))
        if review is not None and review.status != ReviewStatus.CANCELLED.value:
            review.status = ReviewStatus.FAILED.value
            review.error_message = str(exc)[:500] if isinstance(exc, ValidationAppError) else (
                "Review failed due to an internal error."
            )
            review.progress_message = "Review failed"
            review.completed_at = datetime.now(UTC)
            db.add(review)
            ProjectActivityRepository(db).create(
                project_id=review.project_id,
                actor_id=None,
                action=ProjectActivityAction.REVIEW_FAILED.value,
                metadata={"review_id": str(review.id)},
            )
            db.commit()
            logger.warning(
                "review_failed review_id=%s error_type=%s",
                review_id,
                type(exc).__name__,
            )
    finally:
        if workspace is not None:
            workspace.cleanup()
        db.close()
