"""Project and dashboard services."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.enums import (
    DEFAULT_REVIEW_CATEGORIES,
    FindingCategory,
    FindingSeverity,
    ProjectActivityAction,
    ProjectHealthStatus,
    ProjectLifecycleStatus,
    ProjectVisibility,
    RepositoryProvider,
    ReviewStatus,
)
from app.models.project import Project
from app.models.review import Review
from app.models.user import User
from app.providers.repository import RepositoryRef, get_repository_provider
from app.repositories.activity import ProjectActivityRepository
from app.repositories.project import ProjectRepository
from app.repositories.review import ReviewRepository
from app.schemas.project import (
    ALLOWED_SORT_FIELDS,
    ActivityItem,
    CreateDevReviewRequest,
    DashboardSummaryResponse,
    IssueDistributionItem,
    PaginatedActivityResponse,
    PaginatedFindingsResponse,
    PaginatedProjectsResponse,
    PaginatedReviewsResponse,
    ProjectActivityResponse,
    ProjectCreateRequest,
    ProjectDeleteRequest,
    ProjectResponse,
    ProjectUpdateRequest,
    QualityTrendPoint,
    ReviewActivityPoint,
    ReviewDetailResponse,
    ReviewFileContentResponse,
    ReviewFileListResponse,
    ReviewFileMeta,
    ReviewFindingResponse,
    ReviewResponse,
    StartReviewRequest,
    ZipUploadMetaResponse,
)
from app.services.authorization import AuthorizationService
from app.services.organization import OrganizationService
from app.services.review_source import ReviewSourceStorage, sanitize_review_relative_path
from app.services.zip_validation import validate_zip_upload
from app.storage import build_upload_key, get_storage_backend


CATEGORY_COLORS = {
    "Security": "#EF4444",
    "Bugs": "#F59E0B",
    "Bug": "#F59E0B",
    "Performance": "#3B82F6",
    "Architecture": "#A78BFA",
    "Quality": "#22C55E",
    "Documentation": "#94A3B8",
    "Testing": "#14B8A6",
}


def _latest_completed_review(project: Project) -> Review | None:
    completed = [
        review
        for review in project.reviews
        if review.status
        in {ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value}
    ]
    if not completed:
        return None
    return sorted(
        completed,
        key=lambda item: item.completed_at or item.created_at,
        reverse=True,
    )[0]


def compute_project_health(project: Project) -> ProjectHealthStatus:
    latest = _latest_completed_review(project)
    if latest is None:
        return ProjectHealthStatus.NO_DATA
    if latest.critical_count > 0 or (
        latest.quality_score is not None and latest.quality_score < 6
    ):
        return ProjectHealthStatus.CRITICAL
    if latest.high_count > 0 or (
        latest.quality_score is not None and latest.quality_score < 8
    ):
        return ProjectHealthStatus.WARNING
    return ProjectHealthStatus.HEALTHY


def _total_pages(total: int, page_size: int) -> int:
    if page_size <= 0:
        return 0
    return math.ceil(total / page_size) if total else 0


def serialize_project(project: Project) -> ProjectResponse:
    latest = _latest_completed_review(project)
    open_issues = latest.findings_count if latest else 0
    security_issues = (latest.critical_count + latest.high_count) if latest else 0
    security_score = None
    if latest is not None:
        security_score = max(
            0, 100 - (latest.critical_count * 15 + latest.high_count * 5)
        )
    provider = RepositoryProvider(project.repository_provider)
    provider_impl = get_repository_provider(provider)
    categories = project.enabled_categories or list(DEFAULT_REVIEW_CATEGORIES)
    if isinstance(categories, str):
        categories = list(DEFAULT_REVIEW_CATEGORIES)

    provider_status = provider_impl.connection_status()
    if provider == RepositoryProvider.GITHUB and project.github_owner and project.github_repo:
        provider_status = f"GitHub · {project.github_owner}/{project.github_repo}"
    elif (
        provider == RepositoryProvider.AZURE_DEVOPS
        and project.azure_organization
        and project.azure_repository_name
    ):
        provider_status = (
            f"Azure DevOps · {project.azure_organization}/"
            f"{project.azure_project or '-'}/{project.azure_repository_name}"
        )

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        repository_url=project.repository_url,
        repository_provider=provider,
        default_branch=project.default_branch,
        primary_language=project.primary_language,
        status=ProjectLifecycleStatus(project.status),
        health=compute_project_health(project),
        quality_score=latest.quality_score if latest else None,
        security_score=security_score,
        open_issues=open_issues,
        security_issues=security_issues,
        total_reviews=len(project.reviews),
        last_review_at=project.last_review_at,
        archived_at=project.archived_at,
        default_severity=FindingSeverity(project.default_severity),
        enabled_categories=list(categories),
        provider_status=provider_status,
        organization_id=project.organization_id,
        visibility=ProjectVisibility(project.visibility),
        github_owner=project.github_owner,
        github_repo=project.github_repo,
        github_repo_id=project.github_repo_id,
        last_analyzed_commit=project.last_analyzed_commit,
        azure_organization=project.azure_organization,
        azure_project=project.azure_project,
        azure_project_id=project.azure_project_id,
        azure_repository_id=project.azure_repository_id,
        azure_repository_name=project.azure_repository_name,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def serialize_review(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        project_id=review.project_id,
        project_name=review.project.name if review.project else "Unknown",
        status=ReviewStatus(review.status),
        branch=review.branch,
        commit_sha=review.commit_sha,
        source_provider=review.source_provider,
        repository_full_name=review.repository_full_name,
        quality_score=review.quality_score,
        security_score=review.security_score,
        reliability_score=review.reliability_score,
        performance_score=review.performance_score,
        architecture_score=review.architecture_score,
        maintainability_score=review.maintainability_score,
        testing_score=review.testing_score,
        critical_count=review.critical_count,
        high_count=review.high_count,
        medium_count=review.medium_count,
        low_count=review.low_count,
        info_count=review.info_count,
        findings_count=review.findings_count,
        progress_message=review.progress_message,
        error_message=review.error_message,
        language_summary=review.language_summary,
        ai_analysis_available=bool(review.ai_analysis_available),
        started_at=review.started_at,
        completed_at=review.completed_at,
        created_at=review.created_at,
    )


def serialize_review_detail(review: Review) -> ReviewDetailResponse:
    base = serialize_review(review)
    manifest = review.source_file_manifest or []
    return ReviewDetailResponse(
        **base.model_dump(),
        findings=[
            ReviewFindingResponse.model_validate(finding) for finding in review.findings
        ],
        source_file_count=len(manifest) if isinstance(manifest, list) else 0,
    )


def serialize_activity(activity) -> ProjectActivityResponse:
    return ProjectActivityResponse(
        id=activity.id,
        project_id=activity.project_id,
        actor_id=activity.actor_id,
        action=ProjectActivityAction(activity.action),
        metadata=activity.metadata_json or {},
        created_at=activity.created_at,
    )


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.reviews = ReviewRepository(db)
        self.activities = ProjectActivityRepository(db)
        self.authz = AuthorizationService(db)
        self.organizations = OrganizationService(db)

    def _require_accessible(self, user: User, project_id: UUID) -> Project:
        project = self.projects.get_accessible(project_id, user.id)
        if project is None:
            raise NotFoundError("Project not found.")
        return project

    def _require_manage(self, user: User, project_id: UUID) -> Project:
        project = self._require_accessible(user, project_id)
        if not self.authz.can_manage_project(user, project):
            raise NotFoundError("Project not found.")
        return project

    def _require_reviewer(self, user: User, project_id: UUID) -> Project:
        project = self._require_accessible(user, project_id)
        if not self.authz.can_start_review(user, project):
            raise NotFoundError("Project not found.")
        return project

    def _record(
        self,
        project: Project,
        actor: User,
        action: ProjectActivityAction,
        metadata: dict | None = None,
    ) -> None:
        self.activities.create(
            project_id=project.id,
            actor_id=actor.id,
            action=action.value,
            metadata=metadata or {},
        )

    def create_project(self, owner: User, payload: ProjectCreateRequest) -> ProjectResponse:
        provider = get_repository_provider(payload.repository_provider)
        provider.validate_ref(
            RepositoryRef(
                provider=payload.repository_provider,
                url=payload.repository_url,
                default_branch=payload.default_branch,
            )
        )
        if payload.organization_id is not None:
            if not self.authz.can_manage_organization(owner, payload.organization_id):
                # Members cannot create org projects unless admin; owners/admins can.
                # Also allow members? Spec: ADMIN manage projects. MEMBER access assigned.
                # Creating projects = org admin capability.
                raise NotFoundError("Organization not found.")
            organization_id = payload.organization_id
        else:
            organization_id = self.organizations.ensure_personal_organization(owner).id

        project = self.projects.create(
            name=payload.name,
            description=payload.description,
            repository_url=payload.repository_url,
            repository_provider=payload.repository_provider.value,
            default_branch=payload.default_branch,
            primary_language=payload.primary_language,
            owner_id=owner.id,
            organization_id=organization_id,
            visibility=payload.visibility.value,
            status=ProjectLifecycleStatus.ACTIVE.value,
            default_severity=payload.default_severity.value,
            enabled_categories=payload.enabled_categories,
        )
        self._record(project, owner, ProjectActivityAction.CREATE, {"name": project.name})
        self.db.commit()
        project = self.projects.get_owned(project.id, owner.id)
        assert project is not None
        return serialize_project(project)

    def list_projects(
        self,
        owner: User,
        *,
        search: str | None = None,
        status: str | None = None,
        provider: str | None = None,
        language: str | None = None,
        sort_by: str = "updated_at",
        sort_dir: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedProjectsResponse:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        if sort_by not in ALLOWED_SORT_FIELDS:
            raise ValidationAppError("Invalid sort field.")
        if status and status not in {item.value for item in ProjectLifecycleStatus}:
            raise ValidationAppError("Invalid project status.")
        if provider and provider not in {item.value for item in RepositoryProvider}:
            raise ValidationAppError("Invalid repository provider.")

        items, total = self.projects.list_owned(
            owner.id,
            search=search,
            status=status,
            provider=provider,
            language=language,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            page_size=page_size,
        )
        return PaginatedProjectsResponse(
            items=[serialize_project(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    def get_project(self, owner: User, project_id: UUID) -> ProjectResponse:
        project = self._require_accessible(owner, project_id)
        return serialize_project(project)

    def update_project(
        self,
        owner: User,
        project_id: UUID,
        payload: ProjectUpdateRequest,
    ) -> ProjectResponse:
        project = self._require_manage(owner, project_id)

        data = payload.model_dump(exclude_unset=True)
        if "repository_provider" in data and data["repository_provider"] is not None:
            provider_enum = data["repository_provider"]
            get_repository_provider(provider_enum).validate_ref(
                RepositoryRef(
                    provider=provider_enum,
                    url=data.get("repository_url", project.repository_url),
                    default_branch=data.get("default_branch", project.default_branch),
                )
            )
            data["repository_provider"] = provider_enum.value
        if "default_severity" in data and data["default_severity"] is not None:
            data["default_severity"] = data["default_severity"].value

        changed = {key: value for key, value in data.items()}
        for key, value in changed.items():
            setattr(project, key, value)

        self.projects.save(project)
        self._record(
            project,
            owner,
            ProjectActivityAction.UPDATE,
            {"fields": sorted(changed.keys())},
        )
        self.db.commit()
        refreshed = self.projects.get_owned(project_id, owner.id)
        assert refreshed is not None
        return serialize_project(refreshed)

    def archive_project(self, owner: User, project_id: UUID) -> ProjectResponse:
        project = self._require_manage(owner, project_id)
        if project.status == ProjectLifecycleStatus.ARCHIVED.value:
            raise ValidationAppError("Project is already archived.")
        project.status = ProjectLifecycleStatus.ARCHIVED.value
        project.archived_at = datetime.now(UTC)
        self.projects.save(project)
        self._record(project, owner, ProjectActivityAction.ARCHIVE)
        self.db.commit()
        refreshed = self.projects.get_owned(project_id, owner.id)
        assert refreshed is not None
        return serialize_project(refreshed)

    def restore_project(self, owner: User, project_id: UUID) -> ProjectResponse:
        project = self._require_manage(owner, project_id)
        if project.status != ProjectLifecycleStatus.ARCHIVED.value:
            raise ValidationAppError("Only archived projects can be restored.")
        project.status = ProjectLifecycleStatus.ACTIVE.value
        project.archived_at = None
        self.projects.save(project)
        self._record(project, owner, ProjectActivityAction.RESTORE)
        self.db.commit()
        refreshed = self.projects.get_owned(project_id, owner.id)
        assert refreshed is not None
        return serialize_project(refreshed)

    def delete_project(
        self,
        owner: User,
        project_id: UUID,
        payload: ProjectDeleteRequest,
    ) -> None:
        project = self._require_manage(owner, project_id)
        if payload.confirmation_name.strip() != project.name:
            raise ValidationAppError("Confirmation name does not match the project name.")
        # Hard delete cascades reviews, findings, and activity via FK/ORM.
        self.projects.delete(project)
        self.db.commit()

    def list_project_reviews(
        self,
        owner: User,
        project_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedReviewsResponse:
        project = self._require_accessible(owner, project_id)
        return self.list_reviews(owner, project_id=project_id, page=page, page_size=page_size)

    def list_reviews(
        self,
        owner: User,
        *,
        project_id: UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedReviewsResponse:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        if status and status not in {item.value for item in ReviewStatus}:
            raise ValidationAppError("Invalid review status.")
        items, total = self.reviews.list_for_owner(
            owner.id,
            project_id=project_id,
            status=status,
            page=page,
            page_size=page_size,
        )
        return PaginatedReviewsResponse(
            items=[serialize_review(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    def get_review(self, owner: User, review_id: UUID) -> ReviewDetailResponse:
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        return serialize_review_detail(review)

    def list_review_files(self, owner: User, review_id: UUID) -> ReviewFileListResponse:
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        manifest = review.source_file_manifest or []
        files: list[ReviewFileMeta] = []
        if isinstance(manifest, list):
            for item in manifest:
                if not isinstance(item, dict) or not item.get("path"):
                    continue
                files.append(
                    ReviewFileMeta(
                        path=str(item["path"]),
                        language=item.get("language"),
                        size=item.get("size"),
                        line_count=item.get("line_count"),
                    )
                )
        return ReviewFileListResponse(review_id=review.id, files=files)

    def get_review_file(
        self,
        owner: User,
        review_id: UUID,
        file_path: str,
    ) -> ReviewFileContentResponse:
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        relative = sanitize_review_relative_path(file_path)
        manifest = review.source_file_manifest or []
        allowed = {
            str(item.get("path"))
            for item in manifest
            if isinstance(item, dict) and item.get("path")
        }
        if allowed and relative not in allowed:
            raise NotFoundError("File not found.")
        storage = ReviewSourceStorage()
        try:
            raw = storage.get_file(str(review.project_id), str(review.id), relative)
        except NotFoundError:
            raise NotFoundError("File not found.") from None
        truncated = False
        max_bytes = get_settings().max_review_file_size
        if len(raw) > max_bytes:
            raw = raw[:max_bytes]
            truncated = True
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = raw.decode("utf-8", errors="replace")
        language = None
        if isinstance(manifest, list):
            for item in manifest:
                if isinstance(item, dict) and item.get("path") == relative:
                    language = item.get("language")
                    break
        if language is None:
            from app.review_engine.languages import detect_language

            language = detect_language(relative)
        return ReviewFileContentResponse(
            path=relative,
            language=language,
            content=content,
            size=len(raw),
            truncated=truncated,
        )

    def list_project_findings(
        self,
        owner: User,
        project_id: UUID,
        *,
        severity: str | None = None,
        category: str | None = None,
        file_path: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedFindingsResponse:
        project = self._require_accessible(owner, project_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        if severity and severity not in {item.value for item in FindingSeverity}:
            raise ValidationAppError("Invalid severity.")
        items, total = self.reviews.list_findings_for_project(
            owner.id,
            project_id,
            severity=severity,
            category=category,
            file_path=file_path,
            page=page,
            page_size=page_size,
        )
        return PaginatedFindingsResponse(
            items=[ReviewFindingResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    def list_project_activity(
        self,
        owner: User,
        project_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedActivityResponse:
        project = self._require_accessible(owner, project_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        items, total = self.activities.list_for_project(
            project_id, page=page, page_size=page_size
        )
        return PaginatedActivityResponse(
            items=[serialize_activity(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    def start_review(
        self,
        owner: User,
        project_id: UUID,
        payload: StartReviewRequest,
    ) -> ReviewDetailResponse:
        """Create a queued review and dispatch the worker pipeline."""
        from app.core.config import get_settings
        from app.review_engine.pipeline import run_review_pipeline

        project = self._require_reviewer(owner, project_id)
        if project.status == ProjectLifecycleStatus.ARCHIVED.value:
            raise ValidationAppError("Archived projects cannot start reviews.")

        categories = payload.categories or project.enabled_categories or list(
            DEFAULT_REVIEW_CATEGORIES
        )
        branch = (payload.branch or project.default_branch).strip() or project.default_branch
        commit_sha: str | None = None
        source_provider: str | None = None
        repository_full_name: str | None = None

        if project.repository_provider == RepositoryProvider.GITHUB.value:
            from app.models.enums import ReviewSourceProvider
            from app.services.github_service import GitHubService

            github = GitHubService(self.db)
            commit_sha = github.resolve_commit(owner, project, branch)
            source_provider = ReviewSourceProvider.GITHUB.value
            if project.github_owner and project.github_repo:
                repository_full_name = f"{project.github_owner}/{project.github_repo}"
        elif project.repository_provider == RepositoryProvider.AZURE_DEVOPS.value:
            from app.models.enums import ReviewSourceProvider
            from app.services.azure_devops_service import AzureDevOpsService

            azure = AzureDevOpsService(self.db)
            commit_sha = azure.resolve_commit(owner, project, branch)
            source_provider = ReviewSourceProvider.AZURE_DEVOPS.value
            if project.azure_organization and project.azure_repository_name:
                project_part = project.azure_project or ""
                repository_full_name = (
                    f"{project.azure_organization}/{project_part}/"
                    f"{project.azure_repository_name}"
                )
        elif project.repository_provider == RepositoryProvider.UPLOAD.value:
            from app.models.enums import ReviewSourceProvider

            source_provider = ReviewSourceProvider.UPLOAD.value

        review = self.reviews.create(
            project_id=project.id,
            status=ReviewStatus.QUEUED.value,
            branch=branch,
            selected_categories=list(categories),
            progress_message="Queued for analysis",
            ai_analysis_available=True,
            commit_sha=commit_sha,
            source_provider=source_provider,
            repository_full_name=repository_full_name,
        )
        activity_meta = {
            "categories": categories,
            "branch": review.branch,
            "review_id": str(review.id),
        }
        if commit_sha:
            activity_meta["commit_sha"] = commit_sha
        self._record(
            project,
            owner,
            ProjectActivityAction.REVIEW_STARTED,
            activity_meta,
        )
        if source_provider == "github":
            self._record(
                project,
                owner,
                ProjectActivityAction.GITHUB_REVIEW_STARTED,
                {
                    "review_id": str(review.id),
                    "branch": review.branch,
                    "commit_sha": commit_sha,
                    "repository": repository_full_name,
                },
            )
        if source_provider == "azure_devops":
            self._record(
                project,
                owner,
                ProjectActivityAction.AZURE_DEVOPS_REVIEW_STARTED,
                {
                    "review_id": str(review.id),
                    "branch": review.branch,
                    "commit_sha": commit_sha,
                    "repository": repository_full_name,
                },
            )
        self.db.commit()

        settings = get_settings()
        task_id: str | None = None
        if settings.review_inline:
            run_review_pipeline(str(review.id))
            task_id = "inline"
            self.db.expire_all()
        else:
            try:
                from app.workers.review_tasks import run_review_task

                async_result = run_review_task.delay(str(review.id))
                task_id = async_result.id
            except Exception:
                if settings.review_sync_fallback:
                    run_review_pipeline(str(review.id))
                    task_id = "fallback-sync"
                    self.db.expire_all()
                else:
                    raise

        refreshed = self.reviews.get_owned(review.id, owner.id)
        assert refreshed is not None
        if task_id and task_id not in {"inline", "fallback-sync"}:
            refreshed.celery_task_id = task_id
            self.db.add(refreshed)
            self.db.commit()
            self.db.expire_all()
            refreshed = self.reviews.get_owned(review.id, owner.id)
            assert refreshed is not None
        return serialize_review_detail(refreshed)

    def create_dev_review(
        self,
        owner: User,
        project_id: UUID,
        payload: CreateDevReviewRequest,
    ) -> ReviewDetailResponse:
        """Synchronous sample review helper kept for local UI/dev fixtures."""
        project = self._require_reviewer(owner, project_id)
        if project.status == ProjectLifecycleStatus.ARCHIVED.value:
            raise ValidationAppError("Archived projects cannot start reviews.")

        categories = payload.categories or project.enabled_categories
        if not categories:
            categories = list(DEFAULT_REVIEW_CATEGORIES)

        self._record(
            project,
            owner,
            ProjectActivityAction.REVIEW_STARTED,
            {"categories": categories, "branch": payload.branch or project.default_branch},
        )

        now = datetime.now(UTC)
        findings_spec = []
        if payload.with_sample_findings:
            catalog = [
                (
                    FindingSeverity.CRITICAL,
                    FindingCategory.SECURITY,
                    "Hardcoded secret detected",
                    "src/config/settings.py",
                    42,
                    "A credential appears to be embedded in source.",
                ),
                (
                    FindingSeverity.HIGH,
                    FindingCategory.PERFORMANCE,
                    "N+1 query pattern",
                    "src/services/orders.py",
                    88,
                    "Related records are loaded inside a loop.",
                ),
                (
                    FindingSeverity.MEDIUM,
                    FindingCategory.BUG,
                    "Missing null check",
                    "src/api/handlers.py",
                    15,
                    "Optional value may be None before dereference.",
                ),
                (
                    FindingSeverity.LOW,
                    FindingCategory.QUALITY,
                    "Function exceeds complexity threshold",
                    "src/utils/helpers.py",
                    120,
                    "Consider decomposing this function.",
                ),
                (
                    FindingSeverity.INFO,
                    FindingCategory.DOCUMENTATION,
                    "Public API missing docstring",
                    "src/api/routes.py",
                    10,
                    "Document exported endpoints for consumers.",
                ),
                (
                    FindingSeverity.INFO,
                    FindingCategory.TESTING,
                    "Missing unit coverage for critical path",
                    "tests/test_billing.py",
                    1,
                    "Add coverage for failure modes.",
                ),
            ]
            findings_spec = [
                item for item in catalog if item[1].value in set(categories)
            ]

        counts = {severity.value: 0 for severity in FindingSeverity}
        for severity, *_ in findings_spec:
            counts[severity.value] += 1

        penalty = (
            counts[FindingSeverity.CRITICAL.value] * 1.2
            + counts[FindingSeverity.HIGH.value] * 0.6
            + counts[FindingSeverity.MEDIUM.value] * 0.3
            + counts[FindingSeverity.LOW.value] * 0.1
        )
        quality_score = round(max(0.0, 10.0 - penalty), 1)

        review = self.reviews.create(
            project_id=project.id,
            status=ReviewStatus.COMPLETED.value,
            branch=(payload.branch or project.default_branch).strip()
            or project.default_branch,
            quality_score=quality_score,
            critical_count=counts[FindingSeverity.CRITICAL.value],
            high_count=counts[FindingSeverity.HIGH.value],
            medium_count=counts[FindingSeverity.MEDIUM.value],
            low_count=counts[FindingSeverity.LOW.value],
            info_count=counts[FindingSeverity.INFO.value],
            selected_categories=list(categories),
            progress_message="Development sample review",
            started_at=now - timedelta(minutes=2),
            completed_at=now,
        )

        for severity, category, title, file_path, line, description in findings_spec:
            self.reviews.add_finding(
                review_id=review.id,
                file_path=file_path,
                line_number=line,
                end_line=line,
                severity=severity.value,
                category=category.value,
                title=title,
                description=description,
                source="STATIC_ANALYZER",
                confidence=0.7,
            )

        project.last_review_at = now
        self.projects.save(project)
        self._record(
            project,
            owner,
            ProjectActivityAction.REVIEW_COMPLETED,
            {"review_id": str(review.id), "quality_score": quality_score},
        )
        self.db.commit()
        created = self.reviews.get_owned(review.id, owner.id)
        assert created is not None
        return serialize_review_detail(created)

    def cancel_review(self, owner: User, review_id: UUID) -> ReviewDetailResponse:
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        if not self.authz.can_cancel_review(owner, review.project):
            raise NotFoundError("Review not found.")
        if review.status in {
            ReviewStatus.COMPLETED.value,
            ReviewStatus.PARTIAL.value,
            ReviewStatus.FAILED.value,
            ReviewStatus.CANCELLED.value,
        }:
            raise ValidationAppError("Review can no longer be cancelled.")
        review.status = ReviewStatus.CANCELLED.value
        review.progress_message = "Cancelled by user"
        review.completed_at = datetime.now(UTC)
        self.db.add(review)
        self._record(
            review.project,
            owner,
            ProjectActivityAction.REVIEW_CANCELLED,
            {"review_id": str(review.id)},
        )
        self.db.commit()
        refreshed = self.reviews.get_owned(review_id, owner.id)
        assert refreshed is not None
        return serialize_review_detail(refreshed)

    def store_zip_upload(
        self,
        owner: User,
        project_id: UUID,
        *,
        filename: str,
        payload: bytes,
    ) -> ZipUploadMetaResponse:
        project = self._require_reviewer(owner, project_id)
        result = validate_zip_upload(filename, payload)
        key = build_upload_key(str(project.id), filename)
        storage = get_storage_backend()
        storage.upload(key, BytesIO(payload), content_type="application/zip")
        if project.repository_provider != RepositoryProvider.UPLOAD.value:
            project.repository_provider = RepositoryProvider.UPLOAD.value
            self.projects.save(project)
        self._record(
            project,
            owner,
            ProjectActivityAction.UPDATE,
            {
                "upload": True,
                "entry_count": result.entry_count,
                "uncompressed_size": result.uncompressed_size,
            },
        )
        self.db.commit()
        return ZipUploadMetaResponse(
            storage_key=key,
            entry_count=result.entry_count,
            uncompressed_size=result.uncompressed_size,
            filenames=result.filenames,
            message="ZIP validated and stored. Code execution is not performed in Phase 5.",
        )

    def dashboard_summary(self, owner: User) -> DashboardSummaryResponse:
        recent_projects = [
            serialize_project(item) for item in self.projects.list_recent(owner.id)
        ]
        recent_review_models = self.reviews.list_activity(owner.id, limit=6)
        recent_reviews = [serialize_review(item) for item in recent_review_models]

        trend_rows = self.reviews.quality_trend(owner.id)
        activity_rows = self.reviews.review_activity(owner.id)
        distribution_rows = self.reviews.issue_distribution(owner.id)

        days = [
            (datetime.now(UTC) - timedelta(days=offset)).date().isoformat()
            for offset in range(6, -1, -1)
        ]
        trend_map = dict(trend_rows)
        activity_map = dict(activity_rows)
        quality_trend = [
            QualityTrendPoint(date=day[-5:], score=trend_map[day])
            for day in days
            if day in trend_map
        ]
        review_activity = [
            ReviewActivityPoint(date=day[-5:], reviews=activity_map.get(day, 0))
            for day in days
        ]
        if not any(point.reviews for point in review_activity):
            review_activity = []

        issue_distribution = [
            IssueDistributionItem(
                name=name,
                value=value,
                color=CATEGORY_COLORS.get(name, "#94A3B8"),
            )
            for name, value in distribution_rows
        ]

        activity: list[ActivityItem] = []
        for review in recent_review_models:
            activity.append(
                ActivityItem(
                    id=str(review.id),
                    title=f"Review {review.status}",
                    description=f"{review.project.name} · {review.branch}",
                    timestamp=review.created_at,
                    type="review",
                )
            )
        for project in self.projects.list_recent(owner.id, limit=3):
            activity.append(
                ActivityItem(
                    id=f"project-{project.id}",
                    title="Project updated",
                    description=project.name,
                    timestamp=project.updated_at,
                    type="project",
                )
            )
        activity.sort(key=lambda item: item.timestamp, reverse=True)
        activity = activity[:8]

        return DashboardSummaryResponse(
            total_projects=self.projects.count_owned(owner.id),
            total_reviews=self.reviews.count_for_owner(owner.id),
            critical_issues=self.reviews.sum_critical_for_owner(owner.id),
            average_quality_score=self.reviews.average_quality_for_owner(owner.id),
            recent_projects=recent_projects,
            quality_trend=quality_trend,
            issue_distribution=issue_distribution,
            review_activity=review_activity,
            recent_reviews=recent_reviews,
            activity=activity,
        )
