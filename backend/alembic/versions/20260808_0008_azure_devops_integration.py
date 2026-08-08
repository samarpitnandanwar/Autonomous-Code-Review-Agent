"""Alembic migration: Phase 11 Azure DevOps OAuth connections and project metadata."""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0008"
down_revision: Union[str, Sequence[str], None] = "20260808_0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "azure_devops_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("ado_subject_id", sa.String(length=128), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("organization", sa.String(length=200), nullable=True),
        sa.Column("organization_id", sa.String(length=128), nullable=True),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scopes", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.UniqueConstraint("user_id", name="uq_azure_devops_connections_user_id"),
    )
    op.create_index(
        "ix_azure_devops_connections_user_id",
        "azure_devops_connections",
        ["user_id"],
    )
    op.create_index(
        "ix_azure_devops_connections_ado_subject_id",
        "azure_devops_connections",
        ["ado_subject_id"],
    )
    op.create_index(
        "ix_azure_devops_connections_organization",
        "azure_devops_connections",
        ["organization"],
    )

    op.add_column(
        "projects", sa.Column("azure_organization", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "projects", sa.Column("azure_project", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "projects", sa.Column("azure_project_id", sa.String(length=128), nullable=True)
    )
    op.add_column(
        "projects",
        sa.Column("azure_repository_id", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "projects",
        sa.Column("azure_repository_name", sa.String(length=200), nullable=True),
    )
    op.create_index(
        "ix_projects_azure_repository_id",
        "projects",
        ["azure_repository_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_projects_azure_repository_id", table_name="projects")
    op.drop_column("projects", "azure_repository_name")
    op.drop_column("projects", "azure_repository_id")
    op.drop_column("projects", "azure_project_id")
    op.drop_column("projects", "azure_project")
    op.drop_column("projects", "azure_organization")

    op.drop_index(
        "ix_azure_devops_connections_organization",
        table_name="azure_devops_connections",
    )
    op.drop_index(
        "ix_azure_devops_connections_ado_subject_id",
        table_name="azure_devops_connections",
    )
    op.drop_index(
        "ix_azure_devops_connections_user_id",
        table_name="azure_devops_connections",
    )
    op.drop_table("azure_devops_connections")
