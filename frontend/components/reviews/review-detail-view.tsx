"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { FindingList } from "@/components/reviews/finding-list";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/ui/status-badge";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { reviewService } from "@/services/reviews";
import type { FindingSummary } from "@/lib/mock-data/types";
import type { ReviewDetail, ReviewStatus } from "@/types/platform";

const reviewStatusTone: Record<ReviewStatus, "muted" | "warning" | "success" | "danger"> = {
  queued: "muted",
  preparing: "warning",
  scanning: "warning",
  analyzing: "warning",
  aggregating: "warning",
  completed: "success",
  partial: "warning",
  failed: "danger",
  cancelled: "muted",
};

const IN_FLIGHT: ReviewStatus[] = [
  "queued",
  "preparing",
  "scanning",
  "analyzing",
  "aggregating",
];

export function ReviewDetailView() {
  const params = useParams<{ reviewId: string }>();
  const { isAuthenticated, isInitialized } = useAuth();
  const [review, setReview] = useState<ReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelling, setCancelling] = useState(false);

  async function load(options?: { quiet?: boolean }) {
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
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && params.reviewId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated, params.reviewId]);

  useEffect(() => {
    if (!review || !IN_FLIGHT.includes(review.status)) return;
    const handle = window.setInterval(() => {
      void load({ quiet: true });
    }, 2000);
    return () => window.clearInterval(handle);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [review?.status, review?.id]);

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

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-64 w-full" />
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

  const findings: FindingSummary[] = review.findings.map((finding) => ({
    id: finding.id,
    title: finding.title,
    file: finding.file_path,
    line: finding.line_number ?? 0,
    severity: finding.severity,
    category: finding.category,
    description: finding.description,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-3">
          <Button asChild variant="ghost" size="sm" className="-ml-2 w-fit">
            <Link href={`/projects/${review.project_id}`}>
              <ArrowLeft className="size-4" />
              Back to project
            </Link>
          </Button>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className={typography.pageTitle}>{review.project_name}</h1>
            <StatusBadge
              label={review.status}
              tone={reviewStatusTone[review.status]}
            />
          </div>
          <p className="text-sm text-muted">
            Branch <span className="font-mono">{review.branch}</span> ·{" "}
            {formatRelativeTime(review.created_at)}
          </p>
          {review.progress_message ? (
            <p className="text-sm text-muted">{review.progress_message}</p>
          ) : null}
          {review.error_message ? (
            <p className="text-sm text-danger">{review.error_message}</p>
          ) : null}
          {review.ai_analysis_available === false ? (
            <p className="text-sm text-muted">
              AI analysis unavailable — static analysis results are shown.
            </p>
          ) : null}
        </div>
        {IN_FLIGHT.includes(review.status) ? (
          <Button
            variant="outline"
            disabled={cancelling}
            onClick={() => void cancelReview()}
          >
            {cancelling ? "Cancelling..." : "Cancel review"}
          </Button>
        ) : null}
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <Card>
          <CardHeader>
            <CardTitle>Quality</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">
            {review.quality_score?.toFixed(1) ?? "—"}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Critical</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold text-danger">
            {review.critical_count}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>High</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">{review.high_count}</CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Medium</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">
            {review.medium_count}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Low</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">{review.low_count}</CardContent>
        </Card>
      </div>

      {IN_FLIGHT.includes(review.status) ? (
        <Card>
          <CardHeader>
            <CardTitle>Review in progress</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted">
            Status updates automatically while the worker analyzes your source.
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Findings</CardTitle>
          <p className="text-xs text-muted">
            Monaco review editing arrives in Phase 7.
          </p>
        </CardHeader>
        <CardContent>
          {findings.length === 0 ? (
            <EmptyState
              title={
                IN_FLIGHT.includes(review.status)
                  ? "Waiting for findings"
                  : "No findings"
              }
              description={
                IN_FLIGHT.includes(review.status)
                  ? "Findings will appear when analysis completes."
                  : "This review did not surface any issues."
              }
            />
          ) : (
            <FindingList findings={findings} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
