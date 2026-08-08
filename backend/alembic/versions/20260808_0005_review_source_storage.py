"""Alembic migration: Phase 7 review source storage fields."""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260808_0005"
down_revision: Union[str, Sequence[str], None] = "20260808_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "reviews",
        sa.Column("source_storage_key", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "reviews",
        sa.Column(
            "source_file_manifest",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("reviews", "source_file_manifest")
    op.drop_column("reviews", "source_storage_key")
