"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { Bot, ChevronDown, ChevronRight, Copy } from "lucide-react";

import { CodeDiff } from "@/components/code/code-diff";
import { Button } from "@/components/ui/button";
import { FindingSeverityBadge } from "@/components/reviews/finding-severity-badge";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { toMonacoLanguage } from "@/lib/monaco-language";
import { cn } from "@/lib/utils";
import type { ReviewFinding } from "@/types/platform";

async function copyText(label: string, value: string) {
  try {
    await navigator.clipboard.writeText(value);
    toast.success("Copied to clipboard.");
  } catch {
    toast.error(`Unable to copy ${label}.`);
  }
}

function Collapsible({
  title,
  children,
  defaultOpen = true,
}: {
  title: string;
  children: ReactNode;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border-b border-border last:border-b-0">
      <button
        type="button"
        className="flex w-full items-center gap-2 py-3 text-left"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
      >
        {open ? (
          <ChevronDown className="size-4 text-muted" />
        ) : (
          <ChevronRight className="size-4 text-muted" />
        )}
        <span className={typography.label}>{title}</span>
      </button>
      {open ? <div className="pb-4 text-sm text-text">{children}</div> : null}
    </div>
  );
}

function sourceLabel(source?: string | null): string {
  if (source === "AI_AGENT") return "AI Agent";
  return "Static Analyzer";
}

export interface FindingDetailsPanelProps {
  finding: ReviewFinding | null;
  originalSource?: string | null;
  projectId?: string | null;
  reviewId?: string | null;
  className?: string;
}

export function FindingDetailsPanel({
  finding,
  originalSource,
  projectId,
  reviewId,
  className,
}: FindingDetailsPanelProps) {
  if (!finding) {
    return (
      <div className={cn("rounded-lg border border-border bg-surface p-4", className)}>
        <p className="text-sm text-muted">Select a finding to view details.</p>
      </div>
    );
  }

  const language = toMonacoLanguage(finding.file_path);
  const authoritativeOriginal =
    originalSource && finding.line_number
      ? extractLines(
          originalSource,
          finding.line_number,
          finding.end_line ?? finding.line_number,
        )
      : finding.original_code;

  const askAiHref =
    projectId && reviewId
      ? `/ai-chat?project_id=${encodeURIComponent(projectId)}&review_id=${encodeURIComponent(reviewId)}&finding_id=${encodeURIComponent(finding.id)}&prompt=${encodeURIComponent("Explain this finding and how I should fix it.")}`
      : null;

  return (
    <div className={cn("rounded-lg border border-border bg-surface p-4", className)}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <FindingSeverityBadge severity={finding.severity} />
            <span className="text-xs text-muted">{finding.category}</span>
          </div>
          <h2 className={typography.sectionTitle}>{finding.title}</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          {askAiHref ? (
            <Button asChild size="sm">
              <Link href={askAiHref}>
                <Bot className="size-3.5" />
                Ask AI
              </Link>
            </Button>
          ) : null}
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => void copyText("file path", finding.file_path)}
          >
            <Copy className="size-3.5" />
            Path
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() =>
              void copyText(
                "finding",
                [
                  finding.title,
                  finding.description,
                  finding.recommendation ?? "",
                ]
                  .filter(Boolean)
                  .join("\n\n"),
              )
            }
          >
            <Copy className="size-3.5" />
            Finding
          </Button>
          {finding.suggested_code ? (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => void copyText("suggested code", finding.suggested_code!)}
            >
              <Copy className="size-3.5" />
              Suggested
            </Button>
          ) : null}
        </div>
      </div>

      <dl className="mb-4 grid gap-2 text-xs text-muted sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <dt className="uppercase tracking-wide">File</dt>
          <dd className="mt-1 font-mono text-text">{finding.file_path}</dd>
        </div>
        <div>
          <dt className="uppercase tracking-wide">Line</dt>
          <dd className="mt-1 text-text">
            {finding.line_number ?? "—"}
            {finding.end_line && finding.end_line !== finding.line_number
              ? `–${finding.end_line}`
              : ""}
          </dd>
        </div>
        {finding.rule_id ? (
          <div>
            <dt className="uppercase tracking-wide">Rule</dt>
            <dd className="mt-1 font-mono text-text">{finding.rule_id}</dd>
          </div>
        ) : null}
        <div>
          <dt className="uppercase tracking-wide">Source</dt>
          <dd className="mt-1 text-text">{sourceLabel(finding.source)}</dd>
        </div>
        {finding.confidence != null ? (
          <div>
            <dt className="uppercase tracking-wide">Confidence</dt>
            <dd className="mt-1 text-text">
              {(finding.confidence * 100).toFixed(0)}%
            </dd>
          </div>
        ) : null}
      </dl>

      <Collapsible title="Description">
        <p className="leading-relaxed text-muted">{finding.description}</p>
      </Collapsible>

      {finding.why_it_matters ? (
        <Collapsible title="Why it matters">
          <p className="leading-relaxed text-muted">{finding.why_it_matters}</p>
        </Collapsible>
      ) : null}

      {finding.recommendation ? (
        <Collapsible title="Recommendation">
          <p className="leading-relaxed text-muted">{finding.recommendation}</p>
        </Collapsible>
      ) : null}

      {authoritativeOriginal ? (
        <Collapsible title="Affected code">
          <pre className="overflow-x-auto rounded-md border border-border bg-[#0A0F1C] p-3 font-mono text-xs text-text">
            {authoritativeOriginal}
          </pre>
        </Collapsible>
      ) : null}

      {finding.suggested_code ? (
        <Collapsible title="Suggested fix">
          <p className="mb-3 text-sm text-muted">
            Suggested change only — nothing is applied to the repository.
          </p>
          <CodeDiff
            original={authoritativeOriginal || finding.original_code || ""}
            suggested={finding.suggested_code}
            language={language}
          />
        </Collapsible>
      ) : null}
    </div>
  );
}

function extractLines(source: string, start: number, end: number): string {
  const lines = source.split("\n");
  const from = Math.max(1, start);
  const to = Math.max(from, end);
  return lines.slice(from - 1, to).join("\n");
}
