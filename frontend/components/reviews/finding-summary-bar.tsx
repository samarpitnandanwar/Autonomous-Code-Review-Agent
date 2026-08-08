"use client";

import { cn } from "@/lib/utils";
import type { FindingSeverity } from "@/types/platform";

export interface FindingCountSummary {
  critical: number;
  high: number;
  medium: number;
  low: number;
  info: number;
}

const SEVERITIES: Array<{
  key: keyof FindingCountSummary;
  severity: FindingSeverity;
  label: string;
  className: string;
}> = [
  {
    key: "critical",
    severity: "CRITICAL",
    label: "Critical",
    className: "border-danger/40 text-danger hover:bg-danger/10",
  },
  {
    key: "high",
    severity: "HIGH",
    label: "High",
    className: "border-orange-500/40 text-orange-300 hover:bg-orange-500/10",
  },
  {
    key: "medium",
    severity: "MEDIUM",
    label: "Medium",
    className: "border-warning/40 text-warning hover:bg-warning/10",
  },
  {
    key: "low",
    severity: "LOW",
    label: "Low",
    className: "border-primary/40 text-primary hover:bg-primary/10",
  },
  {
    key: "info",
    severity: "INFO",
    label: "Info",
    className: "border-border text-muted hover:bg-surface",
  },
];

export interface FindingSummaryBarProps {
  counts: FindingCountSummary;
  activeSeverity?: FindingSeverity | null;
  onSelectSeverity?: (severity: FindingSeverity | null) => void;
  className?: string;
}

export function FindingSummaryBar({
  counts,
  activeSeverity = null,
  onSelectSeverity,
  className,
}: FindingSummaryBarProps) {
  return (
    <div className={cn("flex flex-wrap gap-2", className)}>
      {SEVERITIES.map((item) => {
        const active = activeSeverity === item.severity;
        return (
          <button
            key={item.key}
            type="button"
            onClick={() =>
              onSelectSeverity?.(active ? null : item.severity)
            }
            className={cn(
              "inline-flex items-center gap-2 rounded-md border px-3 py-1.5 text-xs font-medium transition-colors",
              item.className,
              active && "ring-1 ring-primary/50",
            )}
            aria-pressed={active}
          >
            <span>{item.label}</span>
            <span className="font-mono tabular-nums">{counts[item.key]}</span>
          </button>
        );
      })}
    </div>
  );
}
