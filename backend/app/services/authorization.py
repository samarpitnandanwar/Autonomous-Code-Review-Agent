"""Centralized authorization for organizations, teams, and projects."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.enums import (
    OrganizationRole,
    ProjectRole,
    ProjectVisibility,
)
from app.models.organization import (
    Organization,
    OrganizationMembership,
    ProjectMember,
    Team,
    TeamMembership,
    TeamProjectAccess,
)
from app.models.project import Project
from app.models.user import User

ORG_ROLE_RANK = {
    OrganizationRole.MEMBER.value: 1,
    OrganizationRole.ADMIN.value: 2,
    OrganizationRole.OWNER.value: 3,
}

PROJECT_ROLE_RANK = {
    ProjectRole.PROJECT_VIEWER.value: 1,
    ProjectRole.PROJECT_REVIEWER.value: 2,
    ProjectRole.PROJECT_ADMIN.value: 3,
}


def _max_project_role(*roles: str | None) -> str | None:
    best: str | None = None
    best_rank = 0
    for role in roles:
        if role is None:
            continue
        rank = PROJECT_ROLE_RANK.get(role, 0)
        if rank > best_rank:
            best = role
            best_rank = rank
    return best


class AuthorizationService:
    """Server-side authorization. Never trust client-supplied IDs alone."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_organization(self, organization_id: UUID) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def get_membership(
        self, organization_id: UUID, user_id: UUID
    ) -> OrganizationMembership | None:
        stmt = select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def get_org_role(self, organization_id: UUID, user_id: UUID) -> str | None:
        membership = self.get_membership(organization_id, user_id)
        return membership.role if membership else None

    def can_access_organization(self, user: User, organization_id: UUID) -> bool:
        org = self.get_organization(organization_id)
        if org is None or org.archived_at is not None:
            return False
        return self.get_membership(organization_id, user.id) is not None

    def can_manage_organization(self, user: User, organization_id: UUID) -> bool:
        role = self.get_org_role(organization_id, user.id)
        return role in {OrganizationRole.OWNER.value, OrganizationRole.ADMIN.value}

    def can_manage_members(self, user: User, organization_id: UUID) -> bool:
        return self.can_manage_organization(user, organization_id)

    def can_manage_owner_roles(self, user: User, organization_id: UUID) -> bool:
        return self.get_org_role(organization_id, user.id) == OrganizationRole.OWNER.value

    def can_manage_team(self, user: User, organization_id: UUID) -> bool:
        return self.can_manage_organization(user, organization_id)

    def can_view_reports(self, user: User, organization_id: UUID) -> bool:
        return self.can_access_organization(user, organization_id)

    def resolve_project_role(self, user: User, project: Project) -> str | None:
        if project.owner_id == user.id:
            return ProjectRole.PROJECT_ADMIN.value

        org_role = self.get_org_role(project.organization_id, user.id)
        if org_role is None:
            return None

        if org_role in {OrganizationRole.OWNER.value, OrganizationRole.ADMIN.value}:
            return ProjectRole.PROJECT_ADMIN.value

        roles: list[str | None] = []

        direct = self.db.scalar(
            select(ProjectMember).where(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == user.id,
            )
        )
        if direct is not None:
            roles.append(direct.role)

        team_roles = self.db.scalars(
            select(TeamProjectAccess.role)
            .join(Team, Team.id == TeamProjectAccess.team_id)
            .join(TeamMembership, TeamMembership.team_id == Team.id)
            .where(
                TeamProjectAccess.project_id == project.id,
                TeamMembership.user_id == user.id,
                Team.organization_id == project.organization_id,
            )
        ).all()
        roles.extend(team_roles)

        if project.visibility == ProjectVisibility.ORGANIZATION.value:
            roles.append(ProjectRole.PROJECT_VIEWER.value)

        return _max_project_role(*roles)

    def can_access_project(self, user: User, project: Project) -> bool:
        return self.resolve_project_role(user, project) is not None

    def can_manage_project(self, user: User, project: Project) -> bool:
        role = self.resolve_project_role(user, project)
        return role == ProjectRole.PROJECT_ADMIN.value

    def can_start_review(self, user: User, project: Project) -> bool:
        role = self.resolve_project_role(user, project)
        if role is None:
            return False
        return PROJECT_ROLE_RANK[role] >= PROJECT_ROLE_RANK[ProjectRole.PROJECT_REVIEWER.value]

    def can_view_review(self, user: User, project: Project) -> bool:
        return self.can_access_project(user, project)

    def can_cancel_review(self, user: User, project: Project) -> bool:
        return self.can_start_review(user, project)

    def accessible_project_ids_subquery(self, user_id: UUID):
        """SQL expression: project IDs the user may access."""
        org_admin = (
            select(Project.id)
            .join(
                OrganizationMembership,
                OrganizationMembership.organization_id == Project.organization_id,
            )
            .where(
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.role.in_(
                    [OrganizationRole.OWNER.value, OrganizationRole.ADMIN.value]
                ),
            )
        )

        owned = select(Project.id).where(Project.owner_id == user_id)

        direct = (
            select(Project.id)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(ProjectMember.user_id == user_id)
        )

        via_team = (
            select(Project.id)
            .join(TeamProjectAccess, TeamProjectAccess.project_id == Project.id)
            .join(TeamMembership, TeamMembership.team_id == TeamProjectAccess.team_id)
            .where(TeamMembership.user_id == user_id)
        )

        org_visible = (
            select(Project.id)
            .join(
                OrganizationMembership,
                OrganizationMembership.organization_id == Project.organization_id,
            )
            .where(
                OrganizationMembership.user_id == user_id,
                Project.visibility == ProjectVisibility.ORGANIZATION.value,
            )
        )

        return select(Project.id).where(
            or_(
                Project.id.in_(owned),
                Project.id.in_(org_admin),
                Project.id.in_(direct),
                Project.id.in_(via_team),
                Project.id.in_(org_visible),
            )
        )

    def accessible_project_filter(self, user_id: UUID):
        return Project.id.in_(self.accessible_project_ids_subquery(user_id))

    def organization_accessible_project_filter(
        self, user_id: UUID, organization_id: UUID
    ):
        """Projects in an org the user can see (for org dashboards/reports)."""
        return (
            Project.organization_id == organization_id,
            self.accessible_project_filter(user_id),
        )
