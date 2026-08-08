"""Report export helpers (CSV foundation; PDF later)."""

from __future__ import annotations

import csv
import io
from typing import Iterable

from app.schemas.analytics import (
    ProjectComparisonItem,
    RecentReviewItem,
    ReportsOverviewResponse,
)


class ReportService:
    """Export analytics datasets. PDF generation is deferred."""

    def generate_csv(
        self,
        overview: ReportsOverviewResponse,
        *,
        dataset: str = "project_summary",
    ) -> tuple[str, str]:
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        if dataset == "project_summary":
            filename = "codeguardian-project-summary.csv"
            writer.writerow(
                [
                    "project_id",
                    "project_name",
                    "quality_score",
                    "security_score",
                    "reviews_count",
                    "critical_count",
                    "high_count",
                    "last_review_at",
                    "health",
                ]
            )
            for item in overview.project_comparison:
                writer.writerow(_project_row(item))
        elif dataset == "review_summary":
            filename = "codeguardian-review-summary.csv"
            writer.writerow(
                [
                    "review_id",
                    "project_id",
                    "project_name",
                    "status",
                    "branch",
                    "quality_score",
                    "critical_count",
                    "high_count",
                    "findings_count",
                    "ai_analysis_available",
                    "created_at",
                    "completed_at",
                ]
            )
            for item in overview.recent_reviews:
                writer.writerow(_review_row(item))
        elif dataset == "finding_summary":
            filename = "codeguardian-finding-summary.csv"
            writer.writerow(["severity", "count"])
            for item in overview.severity_distribution:
                writer.writerow([item.name, item.value])
            writer.writerow([])
            writer.writerow(["category", "count"])
            for item in overview.category_distribution:
                writer.writerow([item.name, item.value])
        else:
            raise ValueError("Unsupported export dataset.")

        return filename, buffer.getvalue()

    def generate_pdf(self, *_args, **_kwargs) -> None:
        """Reserved for a later phase."""
        raise NotImplementedError("PDF export is not implemented in Phase 9.")


def _project_row(item: ProjectComparisonItem) -> Iterable[object]:
    return [
        str(item.project_id),
        item.project_name,
        item.quality_score if item.quality_score is not None else "",
        item.security_score if item.security_score is not None else "",
        item.reviews_count,
        item.critical_count,
        item.high_count,
        item.last_review_at.isoformat() if item.last_review_at else "",
        item.health,
    ]


def _review_row(item: RecentReviewItem) -> Iterable[object]:
    return [
        str(item.id),
        str(item.project_id),
        item.project_name,
        item.status,
        item.branch,
        item.quality_score if item.quality_score is not None else "",
        item.critical_count,
        item.high_count,
        item.findings_count,
        item.ai_analysis_available,
        item.created_at.isoformat(),
        item.completed_at.isoformat() if item.completed_at else "",
    ]
