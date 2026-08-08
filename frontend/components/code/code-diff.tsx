"use client";

import { CodeBlock } from "@/components/code/code-block";
import { cn } from "@/lib/utils";

export interface CodeDiffProps {
  original: string;
  suggested: string;
  language?: string;
  className?: string;
}

/**
 * Lightweight side-by-side diff preview for Phase 2.
 * Rich Monaco diff editor lands with the review UI in Phase 7.
 */
export function CodeDiff({
  original,
  suggested,
  language = "text",
  className,
}: CodeDiffProps) {
  return (
    <div className={cn("grid gap-4 lg:grid-cols-2", className)}>
      <div>
        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted">
          Original
        </p>
        <CodeBlock code={original} language={language} />
      </div>
      <div>
        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted">
          Suggested
        </p>
        <CodeBlock code={suggested} language={language} />
      </div>
    </div>
  );
}
