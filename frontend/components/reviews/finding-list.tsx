"use client";

import { useState } from "react";

import { EmptyState } from "@/components/ui/empty-state";
import { FindingCard } from "@/components/reviews/finding-card";
import type { FindingSummary } from "@/lib/mock-data/types";
import { cn } from "@/lib/utils";

export interface FindingListProps {
  findings: FindingSummary[];
  selectedId?: string;
  onSelect?: (id: string) => void;
  className?: string;
}

export function FindingList({
  findings,
  selectedId,
  onSelect,
  className,
}: FindingListProps) {
  const [internalSelected, setInternalSelected] = useState<string | undefined>(
    selectedId ?? findings[0]?.id,
  );
  const activeId = selectedId ?? internalSelected;

  if (findings.length === 0) {
    return (
      <EmptyState
        title="No findings"
        description="This review did not surface any issues."
        className={className}
      />
    );
  }

  return (
    <div className={cn("space-y-3", className)}>
      {findings.map((finding) => (
        <FindingCard
          key={finding.id}
          finding={finding}
          selected={finding.id === activeId}
          onSelect={(id) => {
            setInternalSelected(id);
            onSelect?.(id);
          }}
        />
      ))}
    </div>
  );
}
