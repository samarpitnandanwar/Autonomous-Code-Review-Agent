"""ReviewFinding ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import FindingSeverity

if TYPE_CHECKING:
    from app.models.review import Review


class ReviewFinding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "review_findings"

    review_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    line_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=FindingSeverity.INFO.value,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="Quality")
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    review: Mapped[Review] = relationship("Review", back_populates="findings")
