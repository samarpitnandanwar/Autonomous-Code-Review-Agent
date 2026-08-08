"""Organization, team, invitation, and project-access services."""

from __future__ import annotations

import hashlib
import math
import re
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.models.enums import (
    OrganizationActivityAction,
    OrganizationRole,
    ProjectRole,
    ProjectVisibility,
    ReviewStatus,
)
from app.models.organization import (
    Organization,
    OrganizationActivity,
    OrganizationInvitation,
    OrganizationMembership,
    ProjectMember,
    Team,
    TeamMembership,
    TeamProjectAccess,
)
from app.models.project import Project
from app.models.review import Review
from app.models.user import User
from app.schemas.organization import (
    InvitationAcceptResponse,
    InvitationCreateRequest,
    InvitationResponse,
    MemberResponse,
    MemberRoleUpdateRequest,
    OrganizationActivityResponse,
    OrganizationCreateRequest,
    OrganizationDashboardResponse,
    OrganizationResponse,
    OrganizationStatsResponse,
    OrganizationUpdateRequest,
    OwnershipTransferRequest,
    PaginatedActivityResponse,
    PaginatedInvitationsResponse,
    PaginatedMembersResponse,
    PaginatedTeamsResponse,
    ProjectAccessMemberEntry,
    ProjectAccessResponse,
    ProjectAccessTeamEntry,
    ProjectAccessUpdateRequest,
    TeamCreateRequest,
    TeamMemberAddRequest,
    TeamMemberResponse,
    TeamResponse,
    TeamUpdateRequest,
)
from app.services.authorization import ORG_ROLE_RANK, AuthorizationService
from app.services.email import (
    EmailService,
    InvitationEmailPayload,
    RoleChangeEmailPayload,
    get_email_service,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:100] or "org"


def _total_pages(total: int, page_size: int) -> int:
    if page_size <= 0:
        return 0
    return math.ceil(total / page_size) if total else 0


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class OrganizationService:
    def __init__(
        self,
        db: Session,
        *,
        email_service: EmailService | None = None,
        frontend_base_url: str = "http://localhost:3000",
    ) -> None:
        self.db = db
        self.authz = AuthorizationService(db)
        self.email = email_service or get_email_service()
        self.frontend_base_url = frontend_base_url.rstrip("/")

    # ------------------------------------------------------------------ helpers
    def _unique_org_slug(self, base: str) -> str:
        slug = _slugify(base)
        candidate = slug
        idx = 1
        while self.db.scalar(select(Organization.id).where(Organization.slug == candidate)):
            candidate = f"{slug}-{idx}"[:100]
            idx += 1
        return candidate

    def _unique_team_slug(self, organization_id: UUID, base: str) -> str:
        slug = _slugify(base)
        candidate = slug
        idx = 1
        while self.db.scalar(
            select(Team.id).where(
                Team.organization_id == organization_id,
                Team.slug == candidate,
            )
        ):
            candidate = f"{slug}-{idx}"[:100]
            idx += 1
        return candidate

    def _record(
        self,
        organization_id: UUID,
        actor: User | None,
        action: OrganizationActivityAction,
        metadata: dict | None = None,
    ) -> None:
        event = OrganizationActivity(
            organization_id=organization_id,
            actor_id=actor.id if actor else None,
            action=action.value,
            metadata_json=metadata or {},
        )
        self.db.add(event)

    def _require_org(self, organization_id: UUID) -> Organization:
        org = self.authz.get_organization(organization_id)
        if org is None or org.archived_at is not None:
            raise NotFoundError("Organization not found.")
        return org

    def _require_member(self, user: User, organization_id: UUID) -> OrganizationMembership:
        membership = self.authz.get_membership(organization_id, user.id)
        if membership is None:
            raise NotFoundError("Organization not found.")
        return membership

    def _serialize_org(
        self, org: Organization, *, role: str | None = None
    ) -> OrganizationResponse:
        return OrganizationResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            description=org.description,
            role=OrganizationRole(role) if role else None,
            created_by=org.created_by,
            archived_at=org.archived_at,
            created_at=org.created_at,
            updated_at=org.updated_at,
        )

    def ensure_personal_organization(self, user: User) -> Organization:
        """Create or return the user's personal workspace organization."""
        existing = self.db.scalar(
            select(Organization)
            .join(
                OrganizationMembership,
                OrganizationMembership.organization_id == Organization.id,
            )
            .where(
                OrganizationMembership.user_id == user.id,
                OrganizationMembership.role == OrganizationRole.OWNER.value,
                Organization.slug.like("personal-%"),
            )
            .order_by(Organization.created_at.asc())
        )
        if existing is not None:
            return existing

        name = f"{user.full_name}'s Workspace" if user.full_name else "Personal Workspace"
        org = Organization(
            name=name,
            slug=self._unique_org_slug(f"personal-{user.id}"),
            description="Personal workspace",
            created_by=user.id,
        )
        self.db.add(org)
        self.db.flush()
        membership = OrganizationMembership(
            organization_id=org.id,
            user_id=user.id,
            role=OrganizationRole.OWNER.value,
        )
        self.db.add(membership)
        self._record(
            org.id,
            user,
            OrganizationActivityAction.ORGANIZATION_CREATED,
            {"source": "personal_workspace"},
        )
        self.db.flush()
        return org

    # ----------------------------------------------------------- organizations
    def create_organization(
        self, user: User, payload: OrganizationCreateRequest
    ) -> OrganizationResponse:
        slug = payload.slug or self._unique_org_slug(payload.name)
        if self.db.scalar(select(Organization.id).where(Organization.slug == slug)):
            raise ConflictError("Organization slug already exists.", code="slug_exists")

        org = Organization(
            name=payload.name,
            slug=slug,
            description=payload.description,
            created_by=user.id,
        )
        self.db.add(org)
        self.db.flush()
        self.db.add(
            OrganizationMembership(
                organization_id=org.id,
                user_id=user.id,
                role=OrganizationRole.OWNER.value,
            )
        )
        self._record(
            org.id,
            user,
            OrganizationActivityAction.ORGANIZATION_CREATED,
            {"name": org.name},
        )
        self.db.commit()
        self.db.refresh(org)
        return self._serialize_org(org, role=OrganizationRole.OWNER.value)

    def list_organizations(self, user: User) -> list[OrganizationResponse]:
        # Ensure every user has at least a personal workspace.
        self.ensure_personal_organization(user)
        self.db.commit()

        stmt = (
            select(Organization, OrganizationMembership.role)
            .join(
                OrganizationMembership,
                OrganizationMembership.organization_id == Organization.id,
            )
            .where(
                OrganizationMembership.user_id == user.id,
                Organization.archived_at.is_(None),
            )
            .order_by(Organization.name.asc())
        )
        rows = self.db.execute(stmt).all()
        return [self._serialize_org(org, role=role) for org, role in rows]

    def get_organization(self, user: User, organization_id: UUID) -> OrganizationResponse:
        org = self._require_org(organization_id)
        membership = self._require_member(user, organization_id)
        return self._serialize_org(org, role=membership.role)

    def update_organization(
        self, user: User, organization_id: UUID, payload: OrganizationUpdateRequest
    ) -> OrganizationResponse:
        org = self._require_org(organization_id)
        if not self.authz.can_manage_organization(user, organization_id):
            raise NotFoundError("Organization not found.")
        data = payload.model_dump(exclude_unset=True)
        if "name" in data:
            org.name = data["name"]
        if "description" in data:
            org.description = data["description"]
        self.db.add(org)
        self.db.commit()
        self.db.refresh(org)
        role = self.authz.get_org_role(organization_id, user.id)
        return self._serialize_org(org, role=role)

    def archive_organization(self, user: User, organization_id: UUID, confirm_name: str) -> None:
        """Soft-delete. Full hard delete is deferred."""
        org = self._require_org(organization_id)
        if self.authz.get_org_role(organization_id, user.id) != OrganizationRole.OWNER.value:
            raise NotFoundError("Organization not found.")
        if confirm_name.strip() != org.name:
            raise ValidationAppError("Confirmation name does not match organization name.")
        org.archived_at = datetime.now(UTC)
        self.db.add(org)
        self.db.commit()

    def dashboard(self, user: User, organization_id: UUID) -> OrganizationDashboardResponse:
        org = self._require_org(organization_id)
        membership = self._require_member(user, organization_id)

        members = (
            self.db.scalar(
                select(func.count())
                .select_from(OrganizationMembership)
                .where(OrganizationMembership.organization_id == organization_id)
            )
            or 0
        )
        teams = (
            self.db.scalar(
                select(func.count()).select_from(Team).where(Team.organization_id == organization_id)
            )
            or 0
        )

        project_filters = self.authz.organization_accessible_project_filter(
            user.id, organization_id
        )
        projects = (
            self.db.scalar(
                select(func.count()).select_from(Project).where(*project_filters)
            )
            or 0
        )

        reviews = (
            self.db.scalar(
                select(func.count())
                .select_from(Review)
                .join(Project, Project.id == Review.project_id)
                .where(*project_filters)
            )
            or 0
        )
        quality = self.db.scalar(
            select(func.avg(Review.quality_score))
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(
                *project_filters,
                Review.status.in_([ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]),
                Review.quality_score.is_not(None),
            )
        )
        security = self.db.scalar(
            select(func.avg(Review.security_score))
            .select_from(Review)
            .join(Project, Project.id == Review.project_id)
            .where(
                *project_filters,
                Review.status.in_([ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]),
                Review.security_score.is_not(None),
            )
        )
        critical = (
            self.db.scalar(
                select(func.coalesce(func.sum(Review.critical_count), 0))
                .select_from(Review)
                .join(Project, Project.id == Review.project_id)
                .where(
                    *project_filters,
                    Review.status.in_(
                        [ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value]
                    ),
                )
            )
            or 0
        )

        activity = self.list_activity(user, organization_id, page=1, page_size=8)
        return OrganizationDashboardResponse(
            organization=self._serialize_org(org, role=membership.role),
            stats=OrganizationStatsResponse(
                members=int(members),
                teams=int(teams),
                projects=int(projects),
                reviews=int(reviews),
                quality_score=round(float(quality), 2) if quality is not None else None,
                security_score=round(float(security), 2) if security is not None else None,
                critical_findings=int(critical),
            ),
            recent_activity=activity.items,
        )

    # ----------------------------------------------------------------- members
    def list_members(
        self,
        user: User,
        organization_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedMembersResponse:
        self._require_member(user, organization_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)

        total = (
            self.db.scalar(
                select(func.count())
                .select_from(OrganizationMembership)
                .where(OrganizationMembership.organization_id == organization_id)
            )
            or 0
        )
        rows = self.db.execute(
            select(OrganizationMembership, User)
            .join(User, User.id == OrganizationMembership.user_id)
            .where(OrganizationMembership.organization_id == organization_id)
            .order_by(OrganizationMembership.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        items: list[MemberResponse] = []
        for membership, member_user in rows:
            team_names = list(
                self.db.scalars(
                    select(Team.name)
                    .join(TeamMembership, TeamMembership.team_id == Team.id)
                    .where(
                        Team.organization_id == organization_id,
                        TeamMembership.user_id == member_user.id,
                    )
                    .order_by(Team.name.asc())
                ).all()
            )
            items.append(
                MemberResponse(
                    user_id=member_user.id,
                    email=member_user.email,
                    full_name=member_user.full_name,
                    role=OrganizationRole(membership.role),
                    teams=team_names,
                    joined_at=membership.created_at,
                    status="active" if member_user.is_active else "inactive",
                )
            )
        return PaginatedMembersResponse(
            items=items,
            total=int(total),
            page=page,
            page_size=page_size,
            total_pages=_total_pages(int(total), page_size),
        )

    def _owner_count(self, organization_id: UUID) -> int:
        return int(
            self.db.scalar(
                select(func.count())
                .select_from(OrganizationMembership)
                .where(
                    OrganizationMembership.organization_id == organization_id,
                    OrganizationMembership.role == OrganizationRole.OWNER.value,
                )
            )
            or 0
        )

    def update_member_role(
        self,
        actor: User,
        organization_id: UUID,
        target_user_id: UUID,
        payload: MemberRoleUpdateRequest,
    ) -> MemberResponse:
        self._require_org(organization_id)
        if not self.authz.can_manage_members(actor, organization_id):
            raise NotFoundError("Organization not found.")

        target = self.authz.get_membership(organization_id, target_user_id)
        if target is None:
            raise NotFoundError("Member not found.")

        new_role = payload.role.value
        actor_role = self.authz.get_org_role(organization_id, actor.id)
        assert actor_role is not None

        if new_role == OrganizationRole.OWNER.value and actor_role != OrganizationRole.OWNER.value:
            raise ValidationAppError("Only an OWNER can promote another user to OWNER.")
        if target.role == OrganizationRole.OWNER.value and actor_role != OrganizationRole.OWNER.value:
            raise ValidationAppError("Only an OWNER can change another OWNER's role.")
        if (
            actor_role == OrganizationRole.ADMIN.value
            and ORG_ROLE_RANK.get(new_role, 0) >= ORG_ROLE_RANK[OrganizationRole.ADMIN.value]
            and target.user_id != actor.id
            and new_role == OrganizationRole.ADMIN.value
            and target.role == OrganizationRole.MEMBER.value
        ):
            # Admins may promote members to admin.
            pass
        if (
            actor_role == OrganizationRole.ADMIN.value
            and target.role == OrganizationRole.ADMIN.value
            and new_role == OrganizationRole.MEMBER.value
            and target.user_id != actor.id
        ):
            # Admins may demote other admins to member.
            pass
        if actor_role == OrganizationRole.ADMIN.value and new_role == OrganizationRole.OWNER.value:
            raise ValidationAppError("Only an OWNER can assign the OWNER role.")

        if (
            target.role == OrganizationRole.OWNER.value
            and new_role != OrganizationRole.OWNER.value
            and self._owner_count(organization_id) <= 1
        ):
            raise ValidationAppError(
                "Cannot demote the final OWNER. Transfer ownership first."
            )

        old_role = target.role
        target.role = new_role
        self.db.add(target)
        self._record(
            organization_id,
            actor,
            OrganizationActivityAction.ROLE_CHANGED,
            {
                "user_id": str(target_user_id),
                "old_role": old_role,
                "new_role": new_role,
            },
        )
        target_user = self.db.get(User, target_user_id)
        org = self._require_org(organization_id)
        if target_user is not None:
            self.email.send_role_change_notification(
                RoleChangeEmailPayload(
                    to_email=target_user.email,
                    organization_name=org.name,
                    new_role=new_role,
                    changed_by_name=actor.full_name,
                )
            )
        self.db.commit()
        members = self.list_members(actor, organization_id, page=1, page_size=500)
        for item in members.items:
            if item.user_id == target_user_id:
                return item
        raise NotFoundError("Member not found.")

    def remove_member(
        self, actor: User, organization_id: UUID, target_user_id: UUID
    ) -> None:
        self._require_org(organization_id)
        if not self.authz.can_manage_members(actor, organization_id):
            raise NotFoundError("Organization not found.")

        target = self.authz.get_membership(organization_id, target_user_id)
        if target is None:
            raise NotFoundError("Member not found.")

        if target.user_id == actor.id:
            raise ValidationAppError(
                "You cannot remove yourself. Transfer ownership or leave via a supported flow."
            )
        if target.role == OrganizationRole.OWNER.value:
            if self.authz.get_org_role(organization_id, actor.id) != OrganizationRole.OWNER.value:
                raise ValidationAppError("Only an OWNER can remove another OWNER.")
            if self._owner_count(organization_id) <= 1:
                raise ValidationAppError(
                    "Cannot remove the final OWNER. Transfer ownership first."
                )

        # Remove team memberships in this org only.
        team_ids = list(
            self.db.scalars(
                select(Team.id).where(Team.organization_id == organization_id)
            ).all()
        )
        if team_ids:
            memberships = self.db.scalars(
                select(TeamMembership).where(
                    TeamMembership.team_id.in_(team_ids),
                    TeamMembership.user_id == target_user_id,
                )
            ).all()
            for tm in memberships:
                self.db.delete(tm)

        # Remove direct project memberships for org projects.
        project_ids = list(
            self.db.scalars(
                select(Project.id).where(Project.organization_id == organization_id)
            ).all()
        )
        if project_ids:
            pms = self.db.scalars(
                select(ProjectMember).where(
                    ProjectMember.project_id.in_(project_ids),
                    ProjectMember.user_id == target_user_id,
                )
            ).all()
            for pm in pms:
                self.db.delete(pm)

        self.db.delete(target)
        self._record(
            organization_id,
            actor,
            OrganizationActivityAction.MEMBER_REMOVED,
            {"user_id": str(target_user_id)},
        )
        self.db.commit()

    def transfer_ownership(
        self,
        actor: User,
        organization_id: UUID,
        payload: OwnershipTransferRequest,
    ) -> MemberResponse:
        if self.authz.get_org_role(organization_id, actor.id) != OrganizationRole.OWNER.value:
            raise NotFoundError("Organization not found.")
        target = self.authz.get_membership(organization_id, payload.new_owner_user_id)
        if target is None:
            raise NotFoundError("Member not found.")
        if target.user_id == actor.id:
            raise ValidationAppError("You already own this organization.")

        actor_membership = self.authz.get_membership(organization_id, actor.id)
        assert actor_membership is not None
        target.role = OrganizationRole.OWNER.value
        actor_membership.role = OrganizationRole.ADMIN.value
        self.db.add(target)
        self.db.add(actor_membership)
        self._record(
            organization_id,
            actor,
            OrganizationActivityAction.ROLE_CHANGED,
            {
                "transfer": True,
                "new_owner_user_id": str(payload.new_owner_user_id),
            },
        )
        self.db.commit()
        members = self.list_members(actor, organization_id, page=1, page_size=500)
        for item in members.items:
            if item.user_id == payload.new_owner_user_id:
                return item
        raise NotFoundError("Member not found.")

    # ------------------------------------------------------------------- teams
    def list_teams(
        self,
        user: User,
        organization_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedTeamsResponse:
        self._require_member(user, organization_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        total = (
            self.db.scalar(
                select(func.count()).select_from(Team).where(Team.organization_id == organization_id)
            )
            or 0
        )
        teams = list(
            self.db.scalars(
                select(Team)
                .where(Team.organization_id == organization_id)
                .options(
                    selectinload(Team.memberships),
                    selectinload(Team.project_access),
                )
                .order_by(Team.name.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        items = [
            TeamResponse(
                id=team.id,
                organization_id=team.organization_id,
                name=team.name,
                slug=team.slug,
                description=team.description,
                member_count=len(team.memberships),
                project_count=len(team.project_access),
                created_at=team.created_at,
                updated_at=team.updated_at,
            )
            for team in teams
        ]
        return PaginatedTeamsResponse(
            items=items,
            total=int(total),
            page=page,
            page_size=page_size,
            total_pages=_total_pages(int(total), page_size),
        )

    def create_team(
        self, user: User, organization_id: UUID, payload: TeamCreateRequest
    ) -> TeamResponse:
        self._require_org(organization_id)
        if not self.authz.can_manage_team(user, organization_id):
            raise NotFoundError("Organization not found.")
        slug = payload.slug or self._unique_team_slug(organization_id, payload.name)
        if self.db.scalar(
            select(Team.id).where(
                Team.organization_id == organization_id, Team.slug == slug
            )
        ):
            raise ConflictError("Team slug already exists.", code="team_slug_exists")
        team = Team(
            organization_id=organization_id,
            name=payload.name,
            slug=slug,
            description=payload.description,
        )
        self.db.add(team)
        self.db.flush()
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.TEAM_CREATED,
            {"team_id": str(team.id), "name": team.name},
        )
        self.db.commit()
        self.db.refresh(team)
        return TeamResponse(
            id=team.id,
            organization_id=team.organization_id,
            name=team.name,
            slug=team.slug,
            description=team.description,
            member_count=0,
            project_count=0,
            created_at=team.created_at,
            updated_at=team.updated_at,
        )

    def update_team(
        self,
        user: User,
        organization_id: UUID,
        team_id: UUID,
        payload: TeamUpdateRequest,
    ) -> TeamResponse:
        if not self.authz.can_manage_team(user, organization_id):
            raise NotFoundError("Organization not found.")
        team = self.db.scalar(
            select(Team)
            .where(Team.id == team_id, Team.organization_id == organization_id)
            .options(
                selectinload(Team.memberships),
                selectinload(Team.project_access),
            )
        )
        if team is None:
            raise NotFoundError("Team not found.")
        data = payload.model_dump(exclude_unset=True)
        if "name" in data:
            team.name = data["name"]
        if "description" in data:
            team.description = data["description"]
        self.db.add(team)
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.TEAM_UPDATED,
            {"team_id": str(team.id)},
        )
        self.db.commit()
        self.db.refresh(team)
        return TeamResponse(
            id=team.id,
            organization_id=team.organization_id,
            name=team.name,
            slug=team.slug,
            description=team.description,
            member_count=len(team.memberships),
            project_count=len(team.project_access),
            created_at=team.created_at,
            updated_at=team.updated_at,
        )

    def delete_team(self, user: User, organization_id: UUID, team_id: UUID) -> None:
        if not self.authz.can_manage_team(user, organization_id):
            raise NotFoundError("Organization not found.")
        team = self.db.scalar(
            select(Team).where(Team.id == team_id, Team.organization_id == organization_id)
        )
        if team is None:
            raise NotFoundError("Team not found.")
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.TEAM_DELETED,
            {"team_id": str(team.id), "name": team.name},
        )
        self.db.delete(team)
        self.db.commit()

    def list_team_members(
        self, user: User, organization_id: UUID, team_id: UUID
    ) -> list[TeamMemberResponse]:
        self._require_member(user, organization_id)
        team = self.db.scalar(
            select(Team).where(Team.id == team_id, Team.organization_id == organization_id)
        )
        if team is None:
            raise NotFoundError("Team not found.")
        rows = self.db.execute(
            select(TeamMembership, User)
            .join(User, User.id == TeamMembership.user_id)
            .where(TeamMembership.team_id == team_id)
            .order_by(User.email.asc())
        ).all()
        return [
            TeamMemberResponse(
                user_id=member.id,
                email=member.email,
                full_name=member.full_name,
                joined_at=tm.created_at,
            )
            for tm, member in rows
        ]

    def add_team_member(
        self,
        user: User,
        organization_id: UUID,
        team_id: UUID,
        payload: TeamMemberAddRequest,
    ) -> TeamMemberResponse:
        if not self.authz.can_manage_team(user, organization_id):
            raise NotFoundError("Organization not found.")
        team = self.db.scalar(
            select(Team).where(Team.id == team_id, Team.organization_id == organization_id)
        )
        if team is None:
            raise NotFoundError("Team not found.")
        if self.authz.get_membership(organization_id, payload.user_id) is None:
            raise ValidationAppError("User must be an organization member first.")
        existing = self.db.scalar(
            select(TeamMembership).where(
                TeamMembership.team_id == team_id,
                TeamMembership.user_id == payload.user_id,
            )
        )
        if existing is not None:
            raise ConflictError("User is already on this team.", code="team_member_exists")
        tm = TeamMembership(team_id=team_id, user_id=payload.user_id)
        self.db.add(tm)
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.TEAM_MEMBER_ADDED,
            {"team_id": str(team_id), "user_id": str(payload.user_id)},
        )
        self.db.commit()
        member = self.db.get(User, payload.user_id)
        assert member is not None
        return TeamMemberResponse(
            user_id=member.id,
            email=member.email,
            full_name=member.full_name,
            joined_at=tm.created_at,
        )

    def remove_team_member(
        self,
        user: User,
        organization_id: UUID,
        team_id: UUID,
        member_user_id: UUID,
    ) -> None:
        if not self.authz.can_manage_team(user, organization_id):
            raise NotFoundError("Organization not found.")
        team = self.db.scalar(
            select(Team).where(Team.id == team_id, Team.organization_id == organization_id)
        )
        if team is None:
            raise NotFoundError("Team not found.")
        tm = self.db.scalar(
            select(TeamMembership).where(
                TeamMembership.team_id == team_id,
                TeamMembership.user_id == member_user_id,
            )
        )
        if tm is None:
            raise NotFoundError("Team member not found.")
        self.db.delete(tm)
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.TEAM_MEMBER_REMOVED,
            {"team_id": str(team_id), "user_id": str(member_user_id)},
        )
        self.db.commit()

    # ------------------------------------------------------------- invitations
    def create_invitation(
        self, user: User, organization_id: UUID, payload: InvitationCreateRequest
    ) -> InvitationResponse:
        org = self._require_org(organization_id)
        if not self.authz.can_manage_members(user, organization_id):
            raise NotFoundError("Organization not found.")

        email = str(payload.email).lower().strip()
        # Do not reveal whether email is already registered beyond membership.
        existing_user = self.db.scalar(select(User).where(func.lower(User.email) == email))
        if existing_user is not None:
            if self.authz.get_membership(organization_id, existing_user.id) is not None:
                raise ConflictError(
                    "User is already a member of this organization.",
                    code="already_member",
                )

        raw_token = secrets.token_urlsafe(32)
        token_digest = hash_invitation_token(raw_token)
        invitation = OrganizationInvitation(
            organization_id=organization_id,
            email=email,
            role=payload.role.value,
            token_hash=token_digest,
            expires_at=datetime.now(UTC) + timedelta(days=7),
            invited_by=user.id,
        )
        self.db.add(invitation)
        self.db.flush()
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.MEMBER_INVITED,
            {"email": email, "role": payload.role.value},
        )
        accept_url = f"{self.frontend_base_url}/invitations/accept?token={raw_token}"
        self.email.send_invitation(
            InvitationEmailPayload(
                to_email=email,
                organization_name=org.name,
                invited_by_name=user.full_name,
                role=payload.role.value,
                accept_url=accept_url,
                expires_at=invitation.expires_at.isoformat(),
            )
        )
        self.db.commit()
        self.db.refresh(invitation)
        return InvitationResponse(
            id=invitation.id,
            organization_id=invitation.organization_id,
            email=invitation.email,
            role=OrganizationRole(invitation.role),
            expires_at=invitation.expires_at,
            invited_by=invitation.invited_by,
            accepted_at=invitation.accepted_at,
            revoked_at=invitation.revoked_at,
            created_at=invitation.created_at,
            accept_token=raw_token,
        )

    def list_invitations(
        self,
        user: User,
        organization_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedInvitationsResponse:
        if not self.authz.can_manage_members(user, organization_id):
            raise NotFoundError("Organization not found.")
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        filters = [
            OrganizationInvitation.organization_id == organization_id,
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
        ]
        total = (
            self.db.scalar(
                select(func.count()).select_from(OrganizationInvitation).where(*filters)
            )
            or 0
        )
        items = list(
            self.db.scalars(
                select(OrganizationInvitation)
                .where(*filters)
                .order_by(OrganizationInvitation.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return PaginatedInvitationsResponse(
            items=[
                InvitationResponse(
                    id=item.id,
                    organization_id=item.organization_id,
                    email=item.email,
                    role=OrganizationRole(item.role),
                    expires_at=item.expires_at,
                    invited_by=item.invited_by,
                    accepted_at=item.accepted_at,
                    revoked_at=item.revoked_at,
                    created_at=item.created_at,
                    accept_token=None,
                )
                for item in items
            ],
            total=int(total),
            page=page,
            page_size=page_size,
            total_pages=_total_pages(int(total), page_size),
        )

    def revoke_invitation(
        self, user: User, organization_id: UUID, invitation_id: UUID
    ) -> None:
        if not self.authz.can_manage_members(user, organization_id):
            raise NotFoundError("Organization not found.")
        invitation = self.db.scalar(
            select(OrganizationInvitation).where(
                OrganizationInvitation.id == invitation_id,
                OrganizationInvitation.organization_id == organization_id,
            )
        )
        if invitation is None:
            raise NotFoundError("Invitation not found.")
        invitation.revoked_at = datetime.now(UTC)
        self.db.add(invitation)
        self._record(
            organization_id,
            user,
            OrganizationActivityAction.INVITATION_REVOKED,
            {"invitation_id": str(invitation_id)},
        )
        self.db.commit()

    def accept_invitation(self, user: User, raw_token: str) -> InvitationAcceptResponse:
        if not raw_token or len(raw_token) < 16:
            raise ValidationAppError("Invalid invitation token.")
        digest = hash_invitation_token(raw_token)
        invitation = self.db.scalar(
            select(OrganizationInvitation).where(
                OrganizationInvitation.token_hash == digest
            )
        )
        if invitation is None:
            raise NotFoundError("Invitation not found.")
        if invitation.revoked_at is not None:
            raise ValidationAppError("Invitation has been revoked.")
        if invitation.accepted_at is not None:
            raise ValidationAppError("Invitation has already been used.")
        if invitation.expires_at <= datetime.now(UTC):
            raise ValidationAppError("Invitation has expired.")
        if user.email.lower() != invitation.email.lower():
            raise ValidationAppError("Invitation email does not match the signed-in user.")

        org = self._require_org(invitation.organization_id)
        existing = self.authz.get_membership(org.id, user.id)
        if existing is None:
            self.db.add(
                OrganizationMembership(
                    organization_id=org.id,
                    user_id=user.id,
                    role=invitation.role,
                )
            )
        invitation.accepted_at = datetime.now(UTC)
        # Invalidate token by rotating hash (single-use).
        invitation.token_hash = hash_invitation_token(secrets.token_urlsafe(32))
        self.db.add(invitation)
        self._record(
            org.id,
            user,
            OrganizationActivityAction.MEMBER_JOINED,
            {"email": user.email, "role": invitation.role},
        )
        self.db.commit()
        membership = self.authz.get_membership(org.id, user.id)
        assert membership is not None
        return InvitationAcceptResponse(
            organization=self._serialize_org(org, role=membership.role),
            membership=MemberResponse(
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=OrganizationRole(membership.role),
                teams=[],
                joined_at=membership.created_at,
                status="active",
            ),
        )

    # --------------------------------------------------------------- activity
    def list_activity(
        self,
        user: User,
        organization_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        actor_id: UUID | None = None,
        action: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> PaginatedActivityResponse:
        self._require_member(user, organization_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        filters = [OrganizationActivity.organization_id == organization_id]
        if actor_id is not None:
            filters.append(OrganizationActivity.actor_id == actor_id)
        if action:
            filters.append(OrganizationActivity.action == action)
        if start is not None:
            filters.append(OrganizationActivity.created_at >= start)
        if end is not None:
            filters.append(OrganizationActivity.created_at <= end)

        total = (
            self.db.scalar(
                select(func.count()).select_from(OrganizationActivity).where(*filters)
            )
            or 0
        )
        rows = self.db.execute(
            select(OrganizationActivity, User)
            .outerjoin(User, User.id == OrganizationActivity.actor_id)
            .where(*filters)
            .order_by(OrganizationActivity.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        items = [
            OrganizationActivityResponse(
                id=event.id,
                organization_id=event.organization_id,
                actor_id=event.actor_id,
                actor_name=actor.full_name if actor else None,
                action=event.action,
                metadata=event.metadata_json or {},
                created_at=event.created_at,
            )
            for event, actor in rows
        ]
        return PaginatedActivityResponse(
            items=items,
            total=int(total),
            page=page,
            page_size=page_size,
            total_pages=_total_pages(int(total), page_size),
        )

    # ---------------------------------------------------------- project access
    def get_project_access(self, user: User, project_id: UUID) -> ProjectAccessResponse:
        project = self.db.get(Project, project_id)
        if project is None or not self.authz.can_access_project(user, project):
            raise NotFoundError("Project not found.")

        teams = self.db.execute(
            select(TeamProjectAccess, Team)
            .join(Team, Team.id == TeamProjectAccess.team_id)
            .where(TeamProjectAccess.project_id == project_id)
            .order_by(Team.name.asc())
        ).all()
        members = self.db.execute(
            select(ProjectMember, User)
            .join(User, User.id == ProjectMember.user_id)
            .where(ProjectMember.project_id == project_id)
            .order_by(User.email.asc())
        ).all()
        return ProjectAccessResponse(
            project_id=project.id,
            organization_id=project.organization_id,
            visibility=ProjectVisibility(project.visibility),
            teams=[
                ProjectAccessTeamEntry(
                    team_id=team.id,
                    team_name=team.name,
                    role=ProjectRole(access.role),
                )
                for access, team in teams
            ],
            members=[
                ProjectAccessMemberEntry(
                    user_id=member.id,
                    email=member.email,
                    full_name=member.full_name,
                    role=ProjectRole(pm.role),
                )
                for pm, member in members
            ],
        )

    def update_project_access(
        self, user: User, project_id: UUID, payload: ProjectAccessUpdateRequest
    ) -> ProjectAccessResponse:
        project = self.db.get(Project, project_id)
        if project is None or not self.authz.can_manage_project(user, project):
            raise NotFoundError("Project not found.")

        if payload.visibility is not None:
            project.visibility = payload.visibility.value
            self.db.add(project)

        if payload.teams is not None:
            existing = list(
                self.db.scalars(
                    select(TeamProjectAccess).where(
                        TeamProjectAccess.project_id == project_id
                    )
                ).all()
            )
            for row in existing:
                self.db.delete(row)
            self.db.flush()
            for entry in payload.teams:
                team = self.db.scalar(
                    select(Team).where(
                        Team.id == entry.team_id,
                        Team.organization_id == project.organization_id,
                    )
                )
                if team is None:
                    raise ValidationAppError("Team does not belong to this organization.")
                self.db.add(
                    TeamProjectAccess(
                        team_id=entry.team_id,
                        project_id=project_id,
                        role=entry.role.value,
                    )
                )

        if payload.members is not None:
            existing = list(
                self.db.scalars(
                    select(ProjectMember).where(ProjectMember.project_id == project_id)
                ).all()
            )
            for row in existing:
                self.db.delete(row)
            self.db.flush()
            for entry in payload.members:
                if self.authz.get_membership(project.organization_id, entry.user_id) is None:
                    raise ValidationAppError(
                        "Project members must belong to the organization."
                    )
                self.db.add(
                    ProjectMember(
                        project_id=project_id,
                        user_id=entry.user_id,
                        role=entry.role.value,
                    )
                )

        self._record(
            project.organization_id,
            user,
            OrganizationActivityAction.PROJECT_ACCESS_CHANGED,
            {"project_id": str(project_id)},
        )
        self.db.commit()
        return self.get_project_access(user, project_id)
