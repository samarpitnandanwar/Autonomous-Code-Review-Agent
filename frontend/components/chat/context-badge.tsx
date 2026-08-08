"use client";

import { cn } from "@/lib/utils";

export interface ContextBadgeProps {
  label: string;
  value: string;
  className?: string;
}

export function ContextBadge({ label, value, className }: ContextBadgeProps) {
  return (
    <div
      className={cn(
        "rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs",
        className,
      )}
    >
      <span className="text-muted">{label}: </span>
      <span className="font-medium text-text">{value}</span>
    </div>
  );
}
