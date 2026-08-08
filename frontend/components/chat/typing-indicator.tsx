"use client";

import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

export function TypingIndicator({ className }: { className?: string }) {
  return (
    <div className={cn("flex justify-start", className)}>
      <div className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-xs text-muted">
        <Loader2 className="size-3.5 animate-spin" />
        Thinking…
      </div>
    </div>
  );
}
