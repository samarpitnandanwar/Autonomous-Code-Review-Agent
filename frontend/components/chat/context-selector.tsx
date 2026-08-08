"use client";

import { ContextBadge } from "@/components/chat/context-badge";
import type { ChatContextSelection } from "@/types/chat";

export interface ContextSelectorProps {
  projects: Array<{ id: string; name: string }>;
  reviews: Array<{ id: string; label: string; project_id: string }>;
  findings: Array<{ id: string; label: string; review_id: string }>;
  value: ChatContextSelection;
  onChange: (next: ChatContextSelection) => void;
  disabled?: boolean;
}

export function ContextSelector({
  projects,
  reviews,
  findings,
  value,
  onChange,
  disabled = false,
}: ContextSelectorProps) {
  const projectReviews = value.projectId
    ? reviews.filter((item) => item.project_id === value.projectId)
    : reviews;
  const reviewFindings = value.reviewId
    ? findings.filter((item) => item.review_id === value.reviewId)
    : [];

  const projectName =
    projects.find((item) => item.id === value.projectId)?.name ?? "None";
  const reviewLabel =
    reviews.find((item) => item.id === value.reviewId)?.label ?? "None";
  const findingLabel =
    findings.find((item) => item.id === value.findingId)?.label ?? "None";

  return (
    <div className="space-y-3">
      <div className="grid gap-2 md:grid-cols-3">
        <label className="space-y-1 text-xs text-muted">
          <span>Project</span>
          <select
            className="h-10 w-full rounded-md border border-border bg-surface px-3 text-sm text-text"
            disabled={disabled}
            value={value.projectId ?? ""}
            onChange={(event) =>
              onChange({
                projectId: event.target.value || null,
                reviewId: null,
                findingId: null,
              })
            }
          >
            <option value="">None</option>
            {projects.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1 text-xs text-muted">
          <span>Review</span>
          <select
            className="h-10 w-full rounded-md border border-border bg-surface px-3 text-sm text-text"
            disabled={disabled || !value.projectId}
            value={value.reviewId ?? ""}
            onChange={(event) =>
              onChange({
                ...value,
                reviewId: event.target.value || null,
                findingId: null,
              })
            }
          >
            <option value="">None</option>
            {projectReviews.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1 text-xs text-muted">
          <span>Finding</span>
          <select
            className="h-10 w-full rounded-md border border-border bg-surface px-3 text-sm text-text"
            disabled={disabled || !value.reviewId}
            value={value.findingId ?? ""}
            onChange={(event) =>
              onChange({
                ...value,
                findingId: event.target.value || null,
              })
            }
          >
            <option value="">None</option>
            {reviewFindings.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="flex flex-wrap gap-2">
        <ContextBadge label="Project" value={projectName} />
        <ContextBadge label="Review" value={reviewLabel} />
        <ContextBadge label="Finding" value={findingLabel} />
      </div>
    </div>
  );
}
