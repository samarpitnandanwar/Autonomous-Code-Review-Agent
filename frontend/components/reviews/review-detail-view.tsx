"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Download,
  PanelLeft,
  RefreshCw,
} from "lucide-react";

import { CodeViewer } from "@/components/code/code-viewer";
import { FindingDetailsPanel } from "@/components/reviews/finding-details-panel";
import {
  FindingFilters,
  type FindingFiltersState,
} from "@/components/reviews/finding-filters";
import { FindingList } from "@/components/reviews/finding-list";
import { FindingSummaryBar } from "@/components/reviews/finding-summary-bar";
import { QualityScorePanel } from "@/components/reviews/quality-score-panel";
import { ReviewStatusBadge } from "@/components/reviews/review-status";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { filterFindings, IN_FLIGHT_REVIEW_STATUSES } from "@/lib/review-ui";
import { formatRelativeTime } from "@/lib/utils";
import { useAuth } from "@/hooks/use-auth";
import { reviewService } from "@/services/reviews";
import type { FindingSeverity, ReviewDetail, ReviewFinding } from "@/types/platform";

const DEFAULT_FILTERS: FindingFiltersState = {
  severity: null,
  category: null,
  source: null,
  file: null,
  query: "",
};

function formatDuration(startedAt: string | null, completedAt: string | null): string {
  if (!startedAt) return "—";
  const start = Date.parse(startedAt);
  const end = completedAt ? Date.parse(completedAt) : Date.now();
  if (Number.isNaN(start) || Number.isNaN(end) || end < start) return "—";
  const seconds = Math.round((end - start) / 1000);
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const rem = seconds % 60;
  return `${minutes}m ${rem}s`;
}

function formatAbsolute(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString();
}

export function ReviewDetailView() {
  const params = useParams<{ reviewId: string }>();
  const { isAuthenticated, isInitialized } = useAuth();
  const [review, setReview] = useState<ReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [filters, setFilters] = useState<FindingFiltersState>(DEFAULT_FILTERS);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [fileContent, setFileContent] = useState<string>("");
  const [fileLanguage, setFileLanguage] = useState<string | null>(null);
  const [fileLoading, setFileLoading] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const [findingsOpen, setFindingsOpen] = useState(true);
  const fileCache = useRef<Map<string, { content: string; language: string | null }>>(
    new Map(),
  );

  const load = useCallback(
    async (options?: { quiet?: boolean }) => {
      if (!options?.quiet) {
        setLoading(true);
        setError(null);
      }
      try {
        const data = await reviewService.get(params.reviewId);
        setReview(data);
      } catch (err) {
        if (!options?.quiet) {
          setError(err instanceof ApiError ? err.message : "Unable to load review.");
        }
      } finally {
        if (!options?.quiet) setLoading(false);
      }
    },
    [params.reviewId],
  );

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && params.reviewId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, params.reviewId, load]);

  useEffect(() => {
    if (!review || !IN_FLIGHT_REVIEW_STATUSES.includes(review.status)) return;
    const handle = window.setInterval(() => {
      void load({ quiet: true });
    }, 2500);
    return () => window.clearInterval(handle);
  }, [review, load]);

  const filteredFindings = useMemo(() => {
    if (!review) return [] as ReviewFinding[];
    return filterFindings(review.findings, filters);
  }, [review, filters]);

  const activeFindingId = useMemo(() => {
    if (!filteredFindings.length) return null;
    if (selectedId && filteredFindings.some((item) => item.id === selectedId)) {
      return selectedId;
    }
    return filteredFindings[0]?.id ?? null;
  }, [filteredFindings, selectedId]);

  const selectedFinding =
    filteredFindings.find((item) => item.id === activeFindingId) ?? null;

  const selectedIndex = selectedFinding
    ? filteredFindings.findIndex((item) => item.id === selectedFinding.id)
    : -1;

  useEffect(() => {
    let cancelled = false;

    async function loadSelectedFile() {
      if (!review || !selectedFinding) {
        if (!cancelled) {
          setFileContent("");
          setFileLanguage(null);
          setFileError(null);
          setFileLoading(false);
        }
        return;
      }

      const path = selectedFinding.file_path;
      const cacheKey = `${review.id}:${path}`;
      const cached = fileCache.current.get(cacheKey);
      if (cached) {
        if (!cancelled) {
          setFileContent(cached.content);
          setFileLanguage(cached.language);
          setFileError(null);
          setFileLoading(false);
        }
        return;
      }

      if (!cancelled) {
        setFileLoading(true);
        setFileError(null);
      }
      try {
        const payload = await reviewService.getFile(review.id, path);
        if (cancelled) return;
        fileCache.current.set(cacheKey, {
          content: payload.content,
          language: payload.language,
        });
        setFileContent(payload.content);
        setFileLanguage(payload.language);
      } catch (err) {
        if (cancelled) return;
        setFileContent(selectedFinding.original_code ?? "");
        setFileLanguage(null);
        setFileError(
          err instanceof ApiError
            ? err.message
            : "Source file is unavailable for this finding.",
        );
      } finally {
        if (!cancelled) setFileLoading(false);
      }
    }

    void loadSelectedFile();
    return () => {
      cancelled = true;
    };
  }, [review, selectedFinding]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
        return;
      }
      if (event.key === "j" || event.key === "ArrowDown") {
        if (selectedIndex >= 0 && selectedIndex < filteredFindings.length - 1) {
          event.preventDefault();
          setSelectedId(filteredFindings[selectedIndex + 1].id);
        }
      }
      if (event.key === "k" || event.key === "ArrowUp") {
        if (selectedIndex > 0) {
          event.preventDefault();
          setSelectedId(filteredFindings[selectedIndex - 1].id);
        }
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [filteredFindings, selectedIndex]);

  async function cancelReview() {
    setCancelling(true);
    try {
      const updated = await reviewService.cancel(params.reviewId);
      setReview(updated);
      toast.success("Review cancelled");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to cancel review.");
    } finally {
      setCancelling(false);
    }
  }

  const categories = useMemo(() => {
    if (!review) return [];
    return Array.from(new Set(review.findings.map((item) => item.category))).sort();
  }, [review]);

  const files = useMemo(() => {
    if (!review) return [];
    return Array.from(new Set(review.findings.map((item) => item.file_path))).sort();
  }, [review]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error || !review) {
    return (
      <ErrorState
        title="Review not found"
        message={error ?? "This review is unavailable."}
        onRetry={() => void load()}
      />
    );
  }

  const inFlight = IN_FLIGHT_REVIEW_STATUSES.includes(review.status);
  const isFailed = review.status === "failed";
  const isCancelled = review.status === "cancelled";
  const isPartial = review.status === "partial";
  const isTerminalEmpty =
    !inFlight &&
    review.findings.length === 0 &&
    (review.status === "completed" || review.status === "partial");

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
        <div className="space-y-3">
          <Button asChild variant="ghost" size="sm" className="-ml-2 w-fit">
            <Link href={`/projects/${review.project_id}`}>
              <ArrowLeft className="size-4" />
              Back to project
            </Link>
          </Button>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className={typography.pageTitle}>{review.project_name}</h1>
            <ReviewStatusBadge
              status={review.status}
              message={review.progress_message}
              compact
            />
          </div>
          <p className="text-sm text-muted">
            {review.source_provider === "azure_devops" ? (
              <>
                Azure DevOps
                {" · "}
              </>
            ) : review.source_provider === "github" ? (
              <>
                GitHub
                {" · "}
              </>
            ) : null}
            {review.repository_full_name ? (
              <>
                <span className="font-mono text-text">
                  {review.repository_full_name}
                </span>
                {" · "}
              </>
            ) : null}
            Branch <span className="font-mono text-text">{review.branch}</span>
            {review.commit_sha ? (
              <>
                {" · "}
                Commit{" "}
                <span className="font-mono text-text">
                  {review.commit_sha.slice(0, 7)}
                </span>
              </>
            ) : null}
            {" · "}
            Created {formatRelativeTime(review.created_at)}
            {" · "}
            Duration {formatDuration(review.started_at, review.completed_at)}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => void load()}>
            <RefreshCw className="size-4" />
            Refresh
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled
            title="Report download arrives in a later phase"
          >
            <Download className="size-4" />
            Download Report
          </Button>
          {inFlight ? (
            <Button
              variant="outline"
              size="sm"
              disabled={cancelling}
              onClick={() => void cancelReview()}
            >
              {cancelling ? "Cancelling..." : "Cancel Review"}
            </Button>
          ) : null}
          {isCancelled || isFailed ? (
            <Button asChild size="sm">
              <Link href={`/projects/${review.project_id}`}>
                {isFailed ? "Back to Project" : "Start New Review"}
              </Link>
            </Button>
          ) : null}
        </div>
      </div>

      <ReviewStatusBadge status={review.status} message={review.progress_message} />

      {isPartial ? (
        <div className="rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning">
          Static analysis completed, but AI analysis was unavailable. Static findings
          are shown below.
          <div className="mt-2 flex flex-wrap gap-4 text-xs">
            <span>AI Analysis · Unavailable</span>
            <span>Static Analysis · Completed</span>
          </div>
        </div>
      ) : null}

      {review.ai_analysis_available === false && !isPartial ? (
        <div className="rounded-lg border border-border bg-surface px-4 py-3 text-sm text-muted">
          AI analysis unavailable — static analysis results are shown.
        </div>
      ) : null}

      {isFailed ? (
        <div className="rounded-lg border border-danger/30 bg-danger/10 px-4 py-4">
          <p className="text-sm font-medium text-danger">Review could not be completed.</p>
          <p className="mt-1 text-sm text-muted">
            {review.error_message || "Something went wrong while analyzing this project."}
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button asChild variant="outline" size="sm">
              <Link href={`/projects/${review.project_id}`}>Retry from project</Link>
            </Button>
            <Button asChild size="sm">
              <Link href={`/projects/${review.project_id}`}>Back to Project</Link>
            </Button>
          </div>
        </div>
      ) : null}

      {isCancelled ? (
        <div className="rounded-lg border border-border bg-surface px-4 py-4 text-sm text-muted">
          Review cancelled. No further analysis will run for this attempt.
        </div>
      ) : null}

      {!isFailed && !isCancelled ? (
        <>
          <div className="grid gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
            <QualityScorePanel
              scores={{
                overall: review.quality_score,
                security: review.security_score,
                reliability: review.reliability_score,
                performance: review.performance_score,
                architecture: review.architecture_score,
                maintainability: review.maintainability_score,
                testing: review.testing_score,
              }}
            />
            <div className="space-y-4 rounded-lg border border-border bg-surface p-4">
              <p className={typography.label}>Finding counts</p>
              <FindingSummaryBar
                counts={{
                  critical: review.critical_count,
                  high: review.high_count,
                  medium: review.medium_count,
                  low: review.low_count,
                  info: review.info_count,
                }}
                activeSeverity={filters.severity}
                onSelectSeverity={(severity: FindingSeverity | null) =>
                  setFilters((current) => ({ ...current, severity }))
                }
              />
              <dl className="grid grid-cols-2 gap-3 text-xs text-muted sm:grid-cols-3">
                <div>
                  <dt>Review ID</dt>
                  <dd className="mt-1 font-mono text-text">{review.id.slice(0, 8)}…</dd>
                </div>
                <div>
                  <dt>Created</dt>
                  <dd className="mt-1 text-text">{formatAbsolute(review.created_at)}</dd>
                </div>
                <div>
                  <dt>Started</dt>
                  <dd className="mt-1 text-text">{formatAbsolute(review.started_at)}</dd>
                </div>
                <div>
                  <dt>Completed</dt>
                  <dd className="mt-1 text-text">{formatAbsolute(review.completed_at)}</dd>
                </div>
                <div>
                  <dt>Duration</dt>
                  <dd className="mt-1 text-text">
                    {formatDuration(review.started_at, review.completed_at)}
                  </dd>
                </div>
                <div>
                  <dt>AI analysis</dt>
                  <dd className="mt-1 text-text">
                    {review.ai_analysis_available ? "Available" : "Unavailable"}
                  </dd>
                </div>
              </dl>
            </div>
          </div>

          <FindingFilters
            value={filters}
            categories={categories}
            files={files}
            onChange={setFilters}
          />

          {isTerminalEmpty ? (
            <EmptyState
              title="No actionable findings were detected."
              description="No issues were reported for this review. Quality scores still reflect analyzer output and do not guarantee perfect code."
            />
          ) : null}

          <div className="lg:hidden">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setFindingsOpen((open) => !open)}
            >
              <PanelLeft className="size-4" />
              {findingsOpen ? "Hide findings" : "Show findings"}
              <ChevronDown className="size-4" />
            </Button>
          </div>

          <div className="grid gap-4 xl:grid-cols-[minmax(260px,320px)_minmax(0,1fr)]">
            <div
              className={cnFindingsPanel(findingsOpen)}
            >
              <div className="mb-3 flex items-center justify-between gap-2">
                <p className={typography.label}>
                  Findings ({filteredFindings.length})
                </p>
                {selectedIndex >= 0 ? (
                  <div className="flex items-center gap-1">
                    <span className="text-xs text-muted">
                      {selectedIndex + 1} of {filteredFindings.length}
                    </span>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={selectedIndex <= 0}
                      onClick={() =>
                        setSelectedId(filteredFindings[selectedIndex - 1]?.id ?? null)
                      }
                      aria-label="Previous finding"
                    >
                      <ChevronLeft className="size-4" />
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      disabled={selectedIndex >= filteredFindings.length - 1}
                      onClick={() =>
                        setSelectedId(filteredFindings[selectedIndex + 1]?.id ?? null)
                      }
                      aria-label="Next finding"
                    >
                      <ChevronRight className="size-4" />
                    </Button>
                  </div>
                ) : null}
              </div>
              <FindingList
                findings={filteredFindings}
                selectedId={activeFindingId}
                onSelect={setSelectedId}
                className="max-h-[28rem] pr-1"
                emptyTitle={
                  inFlight ? "Waiting for findings" : "No matching findings"
                }
                emptyDescription={
                  inFlight
                    ? "Findings will appear when analysis completes."
                    : "Try adjusting filters or search."
                }
              />
            </div>

            <div className="space-y-4">
              {fileLoading ? <Skeleton className="h-[420px] w-full" /> : null}
              {!fileLoading ? (
                <CodeViewer
                  value={fileContent || "// Select a finding to load source."}
                  language={fileLanguage || selectedFinding?.file_path}
                  path={selectedFinding?.file_path}
                  highlightStart={selectedFinding?.line_number}
                  highlightEnd={selectedFinding?.end_line}
                  height={420}
                />
              ) : null}
              {fileError ? (
                <p className="text-xs text-muted">{fileError}</p>
              ) : null}
              <FindingDetailsPanel
                finding={selectedFinding}
                originalSource={fileContent || null}
                projectId={review.project_id}
                reviewId={review.id}
              />
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}

function cnFindingsPanel(open: boolean): string {
  return [
    "rounded-lg border border-border bg-surface p-3",
    open ? "block" : "hidden",
    "lg:block",
  ].join(" ");
}
