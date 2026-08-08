"""Alembic migration: Phase 10 GitHub OAuth connections and source metadata."""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0007"
down_revision: Union[str, Sequence[str], None] = "20260808_0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "github_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("github_user_id", sa.String(length=64), nullable=False),
        sa.Column("github_username", sa.String(length=200), nullable=False),
        sa.Column("github_avatar_url", sa.String(length=500), nullable=True),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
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
        sa.UniqueConstraint("user_id", name="uq_github_connections_user_id"),
    )
    op.create_index("ix_github_connections_user_id", "github_connections", ["user_id"])
    op.create_index(
        "ix_github_connections_github_user_id",
        "github_connections",
        ["github_user_id"],
    )

    op.add_column("projects", sa.Column("github_owner", sa.String(length=200), nullable=True))
    op.add_column("projects", sa.Column("github_repo", sa.String(length=200), nullable=True))
    op.add_column("projects", sa.Column("github_repo_id", sa.String(length=64), nullable=True))
    op.add_column(
        "projects",
        sa.Column("last_analyzed_commit", sa.String(length=64), nullable=True),
    )
    op.create_index("ix_projects_github_repo_id", "projects", ["github_repo_id"])

    op.add_column("reviews", sa.Column("commit_sha", sa.String(length=64), nullable=True))
    op.add_column("reviews", sa.Column("source_provider", sa.String(length=50), nullable=True))
    op.add_column(
        "reviews",
        sa.Column("repository_full_name", sa.String(length=400), nullable=True),
    )
    op.create_index("ix_reviews_commit_sha", "reviews", ["commit_sha"])


def downgrade() -> None:
    op.drop_index("ix_reviews_commit_sha", table_name="reviews")
    op.drop_column("reviews", "repository_full_name")
    op.drop_column("reviews", "source_provider")
    op.drop_column("reviews", "commit_sha")

    op.drop_index("ix_projects_github_repo_id", table_name="projects")
    op.drop_column("projects", "last_analyzed_commit")
    op.drop_column("projects", "github_repo_id")
    op.drop_column("projects", "github_repo")
    op.drop_column("projects", "github_owner")

    op.drop_index("ix_github_connections_github_user_id", table_name="github_connections")
    op.drop_index("ix_github_connections_user_id", table_name="github_connections")
    op.drop_table("github_connections")
