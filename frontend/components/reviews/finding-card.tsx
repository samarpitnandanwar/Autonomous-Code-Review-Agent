"use client";

import { FindingSeverityBadge } from "@/components/reviews/finding-severity-badge";
import { cn } from "@/lib/utils";
import type { ReviewFinding } from "@/types/platform";

function sourceLabel(source?: string | null): string {
  if (source === "AI_AGENT") return "AI Agent";
  return "Static Analyzer";
}

export interface FindingCardProps {
  finding: ReviewFinding;
  selected?: boolean;
  onSelect?: (id: string) => void;
  className?: string;
}

export function FindingCard({
  finding,
  selected = false,
  onSelect,
  className,
}: FindingCardProps) {
  const line = finding.line_number;
  return (
    <button
      type="button"
      onClick={() => onSelect?.(finding.id)}
      className={cn("w-full text-left", className)}
      aria-pressed={selected}
    >
      <div
        className={cn(
          "space-y-2 rounded-md border border-border px-3 py-3 transition-colors hover:border-primary/40",
          selected && "border-primary/60 bg-primary/5",
        )}
      >
        <div className="flex items-start justify-between gap-2">
          <FindingSeverityBadge severity={finding.severity} />
          <span className="text-[11px] text-muted">{finding.category}</span>
        </div>
        <h3 className="text-sm font-medium text-text">{finding.title}</h3>
        <p className="truncate font-mono text-[11px] text-muted">
          {finding.file_path}
          {line != null ? `:${line}` : ""}
        </p>
        <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted">
          <span>{sourceLabel(finding.source)}</span>
          {finding.confidence != null ? (
            <span>· {(finding.confidence * 100).toFixed(0)}% conf.</span>
          ) : null}
        </div>
      </div>
    </button>
  );
}
