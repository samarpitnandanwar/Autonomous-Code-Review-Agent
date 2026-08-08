"use client";

import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  Loader2,
  ScanSearch,
  Sparkles,
  XCircle,
} from "lucide-react";

import { typography } from "@/lib/constants/design-tokens";
import {
  REVIEW_STATUS_DESCRIPTIONS,
  getReviewStatusDescription,
  IN_FLIGHT_REVIEW_STATUSES,
  TERMINAL_REVIEW_STATUSES,
} from "@/lib/review-ui";
import { cn } from "@/lib/utils";
import type { ReviewStatus } from "@/types/platform";

export {
  getReviewStatusDescription,
  IN_FLIGHT_REVIEW_STATUSES,
  TERMINAL_REVIEW_STATUSES,
};

const STATUS_META: Record<
  ReviewStatus,
  {
    label: string;
    tone: "muted" | "warning" | "success" | "danger" | "info";
    Icon: typeof Loader2;
    spinning?: boolean;
  }
> = {
  queued: { label: "Queued", tone: "muted", Icon: CircleDashed },
  preparing: { label: "Preparing", tone: "warning", Icon: Loader2, spinning: true },
  scanning: { label: "Scanning", tone: "warning", Icon: ScanSearch, spinning: true },
  analyzing: { label: "Analyzing", tone: "info", Icon: Sparkles, spinning: true },
  aggregating: {
    label: "Aggregating",
    tone: "warning",
    Icon: Loader2,
    spinning: true,
  },
  completed: { label: "Completed", tone: "success", Icon: CheckCircle2 },
  partial: { label: "Partial", tone: "warning", Icon: AlertTriangle },
  failed: { label: "Failed", tone: "danger", Icon: XCircle },
  cancelled: { label: "Cancelled", tone: "muted", Icon: XCircle },
};

const toneClass: Record<string, string> = {
  muted: "border-border bg-surface text-muted",
  warning: "border-warning/30 bg-warning/10 text-warning",
  success: "border-success/30 bg-success/10 text-success",
  danger: "border-danger/30 bg-danger/10 text-danger",
  info: "border-primary/30 bg-primary/10 text-primary",
};

export interface ReviewStatusBadgeProps {
  status: ReviewStatus;
  message?: string | null;
  className?: string;
  compact?: boolean;
}

export function ReviewStatusBadge({
  status,
  message,
  className,
  compact = false,
}: ReviewStatusBadgeProps) {
  const meta = STATUS_META[status];
  const Icon = meta.Icon;
  return (
    <div
      className={cn(
        "inline-flex max-w-full items-start gap-2 rounded-md border px-3 py-2",
        toneClass[meta.tone],
        className,
      )}
      role="status"
    >
      <Icon
        className={cn("mt-0.5 size-4 shrink-0", meta.spinning && "animate-spin")}
        aria-hidden
      />
      <div className="min-w-0 space-y-0.5">
        <p className="text-sm font-medium text-text">{meta.label}</p>
        {!compact ? (
          <p className={typography.caption}>
            {message?.trim() || REVIEW_STATUS_DESCRIPTIONS[status]}
          </p>
        ) : null}
      </div>
    </div>
  );
}
