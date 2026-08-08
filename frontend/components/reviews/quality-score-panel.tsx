"use client";

import { typography } from "@/lib/constants/design-tokens";
import { cn } from "@/lib/utils";

export interface QualityScoreBreakdown {
  overall: number | null;
  security?: number | null;
  reliability?: number | null;
  performance?: number | null;
  architecture?: number | null;
  maintainability?: number | null;
  testing?: number | null;
}

const DIMENSIONS: Array<{
  key: keyof Omit<QualityScoreBreakdown, "overall">;
  label: string;
}> = [
  { key: "security", label: "Security" },
  { key: "reliability", label: "Reliability" },
  { key: "performance", label: "Performance" },
  { key: "architecture", label: "Architecture" },
  { key: "maintainability", label: "Maintainability" },
  { key: "testing", label: "Testing" },
];

function clampScore(value: number | null | undefined): number | null {
  if (value == null || Number.isNaN(value)) return null;
  return Math.max(0, Math.min(10, value));
}

function scoreColor(value: number | null): string {
  if (value == null) return "text-muted";
  if (value >= 8) return "text-success";
  if (value >= 5) return "text-warning";
  return "text-danger";
}

function barColor(value: number | null): string {
  if (value == null) return "bg-border";
  if (value >= 8) return "bg-success";
  if (value >= 5) return "bg-warning";
  return "bg-danger";
}

export interface QualityScorePanelProps {
  scores: QualityScoreBreakdown;
  className?: string;
}

export function QualityScorePanel({ scores, className }: QualityScorePanelProps) {
  const overall = clampScore(scores.overall);
  const circumference = 2 * Math.PI * 42;
  const progress =
    overall == null ? 0 : (overall / 10) * circumference;

  return (
    <div
      className={cn(
        "grid gap-6 rounded-lg border border-border bg-surface p-4 sm:grid-cols-[auto_1fr]",
        className,
      )}
    >
      <div className="flex flex-col items-center justify-center gap-2">
        <div className="relative size-28">
          <svg viewBox="0 0 100 100" className="size-full -rotate-90">
            <circle
              cx="50"
              cy="50"
              r="42"
              fill="none"
              stroke="currentColor"
              strokeWidth="8"
              className="text-border"
            />
            <circle
              cx="50"
              cy="50"
              r="42"
              fill="none"
              stroke="currentColor"
              strokeWidth="8"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={circumference - progress}
              className={scoreColor(overall)}
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={cn("text-2xl font-semibold", scoreColor(overall))}>
              {overall == null ? "—" : overall.toFixed(1)}
            </span>
            <span className={typography.caption}>Overall</span>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <p className={typography.label}>Score breakdown</p>
        {DIMENSIONS.map(({ key, label }) => {
          const value = clampScore(scores[key]);
          const width = value == null ? 0 : (value / 10) * 100;
          return (
            <div key={key} className="space-y-1">
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-muted">{label}</span>
                <span className={cn("text-xs font-medium", scoreColor(value))}>
                  {value == null ? "—" : value.toFixed(1)}
                </span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-border/60">
                <div
                  className={cn("h-full rounded-full transition-all", barColor(value))}
                  style={{ width: `${width}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
