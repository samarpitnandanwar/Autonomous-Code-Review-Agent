"""Alembic migration: Phase 12 organizations, teams, RBAC, and personal-org backfill."""

from __future__ import annotations

import re
import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0009"
down_revision: Union[str, Sequence[str], None] = "20260808_0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:80] or "org"


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("slug", name="uq_organizations_slug"),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"])
    op.create_index("ix_organizations_created_by", "organizations", ["created_by"])

    op.create_table(
        "organization_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "organization_id", "user_id", name="uq_org_membership_user"
        ),
    )
    op.create_index(
        "ix_organization_memberships_organization_id",
        "organization_memberships",
        ["organization_id"],
    )
    op.create_index(
        "ix_organization_memberships_user_id",
        "organization_memberships",
        ["user_id"],
    )
    op.create_index(
        "ix_organization_memberships_role",
        "organization_memberships",
        ["role"],
    )

    op.create_table(
        "teams",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("organization_id", "slug", name="uq_team_org_slug"),
    )
    op.create_index("ix_teams_organization_id", "teams", ["organization_id"])

    op.create_table(
        "team_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "team_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("teams.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("team_id", "user_id", name="uq_team_membership_user"),
    )
    op.create_index("ix_team_memberships_team_id", "team_memberships", ["team_id"])
    op.create_index("ix_team_memberships_user_id", "team_memberships", ["user_id"])

    op.create_table(
        "organization_invitations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "invited_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("token_hash", name="uq_organization_invitations_token_hash"),
    )
    op.create_index(
        "ix_organization_invitations_organization_id",
        "organization_invitations",
        ["organization_id"],
    )
    op.create_index(
        "ix_organization_invitations_email",
        "organization_invitations",
        ["email"],
    )
    op.create_index(
        "ix_organization_invitations_token_hash",
        "organization_invitations",
        ["token_hash"],
    )

    op.create_table(
        "organization_activities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_organization_activities_organization_id",
        "organization_activities",
        ["organization_id"],
    )
    op.create_index(
        "ix_organization_activities_action",
        "organization_activities",
        ["action"],
    )
    op.create_index(
        "ix_organization_activities_actor_id",
        "organization_activities",
        ["actor_id"],
    )

    # Nullable first for backfill.
    op.add_column(
        "projects",
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "projects",
        sa.Column(
            "visibility",
            sa.String(length=50),
            nullable=False,
            server_default="PRIVATE",
        ),
    )
    op.create_index("ix_projects_organization_id", "projects", ["organization_id"])
    op.create_index("ix_projects_visibility", "projects", ["visibility"])

    # Backfill: personal organization per existing user; move their projects.
    conn = op.get_bind()
    users = conn.execute(
        sa.text("SELECT id, first_name, last_name, email FROM users")
    ).mappings().all()
    used_slugs: set[str] = set()
    for user in users:
        user_id = user["id"]
        display = f"{user['first_name']} {user['last_name']}".strip() or user["email"]
        name = f"{display}'s Workspace"
        base_slug = _slugify(f"personal-{user_id}")
        slug = base_slug
        suffix = 1
        while slug in used_slugs:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        used_slugs.add(slug)
        org_id = uuid.uuid4()
        conn.execute(
            sa.text(
                """
                INSERT INTO organizations (id, name, slug, description, created_by, created_at, updated_at)
                VALUES (:id, :name, :slug, :description, :created_by, now(), now())
                """
            ),
            {
                "id": org_id,
                "name": name,
                "slug": slug,
                "description": "Personal workspace migrated from Phase 11 user ownership.",
                "created_by": user_id,
            },
        )
        conn.execute(
            sa.text(
                """
                INSERT INTO organization_memberships
                    (id, organization_id, user_id, role, created_at, updated_at)
                VALUES (:id, :organization_id, :user_id, 'OWNER', now(), now())
                """
            ),
            {
                "id": uuid.uuid4(),
                "organization_id": org_id,
                "user_id": user_id,
            },
        )
        conn.execute(
            sa.text(
                """
                UPDATE projects
                SET organization_id = :organization_id
                WHERE owner_id = :user_id AND organization_id IS NULL
                """
            ),
            {"organization_id": org_id, "user_id": user_id},
        )
        conn.execute(
            sa.text(
                """
                INSERT INTO organization_activities
                    (id, organization_id, actor_id, action, metadata, created_at, updated_at)
                VALUES
                    (:id, :organization_id, :actor_id, 'ORGANIZATION_CREATED',
                     '{"source": "phase12_migration"}'::jsonb, now(), now())
                """
            ),
            {
                "id": uuid.uuid4(),
                "organization_id": org_id,
                "actor_id": user_id,
            },
        )

    # Any remaining orphaned projects (should not exist) get a system personal org.
    orphans = conn.execute(
        sa.text("SELECT id, owner_id FROM projects WHERE organization_id IS NULL")
    ).mappings().all()
    for orphan in orphans:
        org_id = uuid.uuid4()
        owner_id = orphan["owner_id"]
        slug = f"recovered-{orphan['id']}"
        conn.execute(
            sa.text(
                """
                INSERT INTO organizations (id, name, slug, description, created_by, created_at, updated_at)
                VALUES (:id, :name, :slug, :description, :created_by, now(), now())
                """
            ),
            {
                "id": org_id,
                "name": "Recovered Workspace",
                "slug": slug[:100],
                "description": "Recovered during Phase 12 migration.",
                "created_by": owner_id,
            },
        )
        conn.execute(
            sa.text(
                """
                INSERT INTO organization_memberships
                    (id, organization_id, user_id, role, created_at, updated_at)
                VALUES (:id, :organization_id, :user_id, 'OWNER', now(), now())
                ON CONFLICT DO NOTHING
                """
            ),
            {
                "id": uuid.uuid4(),
                "organization_id": org_id,
                "user_id": owner_id,
            },
        )
        conn.execute(
            sa.text("UPDATE projects SET organization_id = :org_id WHERE id = :project_id"),
            {"org_id": org_id, "project_id": orphan["id"]},
        )

    op.alter_column("projects", "organization_id", nullable=False)
    op.create_foreign_key(
        "fk_projects_organization_id",
        "projects",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_table(
        "project_members",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("project_id", "user_id", name="uq_project_member_user"),
    )
    op.create_index("ix_project_members_project_id", "project_members", ["project_id"])
    op.create_index("ix_project_members_user_id", "project_members", ["user_id"])

    op.create_table(
        "team_project_access",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "team_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("teams.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("team_id", "project_id", name="uq_team_project_access"),
    )
    op.create_index(
        "ix_team_project_access_team_id", "team_project_access", ["team_id"]
    )
    op.create_index(
        "ix_team_project_access_project_id", "team_project_access", ["project_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_team_project_access_project_id", table_name="team_project_access")
    op.drop_index("ix_team_project_access_team_id", table_name="team_project_access")
    op.drop_table("team_project_access")

    op.drop_index("ix_project_members_user_id", table_name="project_members")
    op.drop_index("ix_project_members_project_id", table_name="project_members")
    op.drop_table("project_members")

    op.drop_constraint("fk_projects_organization_id", "projects", type_="foreignkey")
    op.drop_index("ix_projects_visibility", table_name="projects")
    op.drop_index("ix_projects_organization_id", table_name="projects")
    op.drop_column("projects", "visibility")
    op.drop_column("projects", "organization_id")

    op.drop_index("ix_organization_activities_actor_id", table_name="organization_activities")
    op.drop_index("ix_organization_activities_action", table_name="organization_activities")
    op.drop_index(
        "ix_organization_activities_organization_id",
        table_name="organization_activities",
    )
    op.drop_table("organization_activities")

    op.drop_index(
        "ix_organization_invitations_token_hash",
        table_name="organization_invitations",
    )
    op.drop_index(
        "ix_organization_invitations_email",
        table_name="organization_invitations",
    )
    op.drop_index(
        "ix_organization_invitations_organization_id",
        table_name="organization_invitations",
    )
    op.drop_table("organization_invitations")

    op.drop_index("ix_team_memberships_user_id", table_name="team_memberships")
    op.drop_index("ix_team_memberships_team_id", table_name="team_memberships")
    op.drop_table("team_memberships")

    op.drop_index("ix_teams_organization_id", table_name="teams")
    op.drop_table("teams")

    op.drop_index("ix_organization_memberships_role", table_name="organization_memberships")
    op.drop_index(
        "ix_organization_memberships_user_id",
        table_name="organization_memberships",
    )
    op.drop_index(
        "ix_organization_memberships_organization_id",
        table_name="organization_memberships",
    )
    op.drop_table("organization_memberships")

    op.drop_index("ix_organizations_created_by", table_name="organizations")
    op.drop_index("ix_organizations_slug", table_name="organizations")
    op.drop_table("organizations")
