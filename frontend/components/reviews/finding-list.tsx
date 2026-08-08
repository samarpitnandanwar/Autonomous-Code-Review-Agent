"use client";

import { EmptyState } from "@/components/ui/empty-state";
import { FindingCard } from "@/components/reviews/finding-card";
import { cn } from "@/lib/utils";
import type { ReviewFinding } from "@/types/platform";

export interface FindingListProps {
  findings: ReviewFinding[];
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  className?: string;
  emptyTitle?: string;
  emptyDescription?: string;
}

export function FindingList({
  findings,
  selectedId,
  onSelect,
  className,
  emptyTitle = "No issues found",
  emptyDescription = "No actionable findings were detected.",
}: FindingListProps) {
  if (findings.length === 0) {
    return (
      <EmptyState
        title={emptyTitle}
        description={emptyDescription}
        className={className}
      />
    );
  }

  return (
    <div className={cn("space-y-2 overflow-y-auto", className)} role="listbox">
      {findings.map((finding) => (
        <FindingCard
          key={finding.id}
          finding={finding}
          selected={finding.id === selectedId}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
