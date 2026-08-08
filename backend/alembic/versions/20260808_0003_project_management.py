"""Alembic migration: project management Phase 5 fields + activity."""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0003"
down_revision: Union[str, Sequence[str], None] = "20260808_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CATEGORIES_JSON = (
    '["Bug", "Security", "Performance", "Architecture", '
    '"Quality", "Documentation", "Testing"]'
)


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "projects",
        sa.Column(
            "default_severity",
            sa.String(length=20),
            nullable=False,
            server_default="INFO",
        ),
    )
    op.add_column(
        "projects",
        sa.Column(
            "enabled_categories",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text(f"'{CATEGORIES_JSON}'::jsonb"),
        ),
    )
    op.execute(
        sa.text(
            "UPDATE projects SET repository_provider = 'none' "
            "WHERE repository_provider IS NULL OR repository_provider = ''"
        )
    )

    op.create_table(
        "project_activities",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("actor_id", sa.UUID(), nullable=True),
        sa.Column("action", sa.String(length=50), nullable=False),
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
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_project_activities_action", "project_activities", ["action"])
    op.create_index("ix_project_activities_actor_id", "project_activities", ["actor_id"])
    op.create_index(
        "ix_project_activities_project_id",
        "project_activities",
        ["project_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_project_activities_project_id", table_name="project_activities")
    op.drop_index("ix_project_activities_actor_id", table_name="project_activities")
    op.drop_index("ix_project_activities_action", table_name="project_activities")
    op.drop_table("project_activities")
    op.drop_column("projects", "enabled_categories")
    op.drop_column("projects", "default_severity")
    op.drop_column("projects", "archived_at")
