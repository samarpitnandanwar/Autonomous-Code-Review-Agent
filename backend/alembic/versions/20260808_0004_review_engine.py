"""Alembic migration: Phase 6 review engine fields."""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0004"
down_revision: Union[str, Sequence[str], None] = "20260808_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("reviews", sa.Column("security_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("reliability_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("performance_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("architecture_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("maintainability_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("testing_score", sa.Float(), nullable=True))
    op.add_column("reviews", sa.Column("progress_message", sa.String(length=500), nullable=True))
    op.add_column("reviews", sa.Column("error_message", sa.Text(), nullable=True))
    op.add_column(
        "reviews",
        sa.Column("selected_categories", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "reviews",
        sa.Column("language_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "reviews",
        sa.Column(
            "ai_analysis_available",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column("reviews", sa.Column("celery_task_id", sa.String(length=200), nullable=True))

    op.add_column("review_findings", sa.Column("rule_id", sa.String(length=120), nullable=True))
    op.add_column("review_findings", sa.Column("why_it_matters", sa.Text(), nullable=True))
    op.add_column("review_findings", sa.Column("recommendation", sa.Text(), nullable=True))
    op.add_column("review_findings", sa.Column("original_code", sa.Text(), nullable=True))
    op.add_column("review_findings", sa.Column("suggested_code", sa.Text(), nullable=True))
    op.add_column("review_findings", sa.Column("confidence", sa.Float(), nullable=True))
    op.add_column(
        "review_findings",
        sa.Column(
            "source",
            sa.String(length=40),
            nullable=False,
            server_default="STATIC_ANALYZER",
        ),
    )
    op.create_index(
        "ix_review_findings_source",
        "review_findings",
        ["source"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_review_findings_source", table_name="review_findings")
    op.drop_column("review_findings", "source")
    op.drop_column("review_findings", "confidence")
    op.drop_column("review_findings", "suggested_code")
    op.drop_column("review_findings", "original_code")
    op.drop_column("review_findings", "recommendation")
    op.drop_column("review_findings", "why_it_matters")
    op.drop_column("review_findings", "rule_id")
    op.drop_column("reviews", "celery_task_id")
    op.drop_column("reviews", "ai_analysis_available")
    op.drop_column("reviews", "language_summary")
    op.drop_column("reviews", "selected_categories")
    op.drop_column("reviews", "error_message")
    op.drop_column("reviews", "progress_message")
    op.drop_column("reviews", "testing_score")
    op.drop_column("reviews", "maintainability_score")
    op.drop_column("reviews", "architecture_score")
    op.drop_column("reviews", "performance_score")
    op.drop_column("reviews", "reliability_score")
    op.drop_column("reviews", "security_score")
