"""FastAPI authorization dependencies for organizations and projects."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.enums import OrganizationRole
from app.models.organization import Organization
from app.models.project import Project
from app.models.user import User
from app.services.authorization import AuthorizationService


def get_authorization_service(db: Session = Depends(get_db)) -> AuthorizationService:
    return AuthorizationService(db)


def require_organization_member(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
) -> Organization:
    org = authz.get_organization(organization_id)
    if org is None or org.archived_at is not None:
        raise NotFoundError("Organization not found.")
    if not authz.can_access_organization(current_user, organization_id):
        raise NotFoundError("Organization not found.")
    return org


def require_organization_admin(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
) -> Organization:
    org = require_organization_member(organization_id, current_user, authz)
    if not authz.can_manage_organization(current_user, organization_id):
        raise NotFoundError("Organization not found.")
    return org


def require_organization_owner(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
) -> Organization:
    org = require_organization_member(organization_id, current_user, authz)
    if authz.get_org_role(organization_id, current_user.id) != OrganizationRole.OWNER.value:
        raise NotFoundError("Organization not found.")
    return org


def require_project_access(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
    db: Session = Depends(get_db),
) -> Project:
    project = db.get(Project, project_id)
    if project is None or not authz.can_access_project(current_user, project):
        raise NotFoundError("Project not found.")
    return project


def require_project_admin(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
    db: Session = Depends(get_db),
) -> Project:
    project = require_project_access(project_id, current_user, authz, db)
    if not authz.can_manage_project(current_user, project):
        raise NotFoundError("Project not found.")
    return project


def require_project_reviewer(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    authz: AuthorizationService = Depends(get_authorization_service),
    db: Session = Depends(get_db),
) -> Project:
    project = require_project_access(project_id, current_user, authz, db)
    if not authz.can_start_review(current_user, project):
        raise NotFoundError("Project not found.")
    return project
