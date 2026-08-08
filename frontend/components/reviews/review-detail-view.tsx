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
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { reviewService } from "@/services/reviews";
import type { FindingSummary } from "@/lib/mock-data/types";
import type { ReviewDetail } from "@/types/platform";

const reviewStatusTone = {
  queued: "muted",
  running: "warning",
  completed: "success",
  failed: "danger",
  cancelled: "muted",
} as const;

export function ReviewDetailView() {
  const params = useParams<{ reviewId: string }>();
  const { isAuthenticated, isInitialized } = useAuth();
  const [review, setReview] = useState<ReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await reviewService.get(params.reviewId);
      setReview(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load review.");
    } finally {
      setLoading(false);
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

      <Card>
        <CardHeader>
          <CardTitle>Findings</CardTitle>
          <p className="text-xs text-muted">
            Monaco review editing arrives in Phase 7. AI engine arrives in Phase 6.
          </p>
        </CardHeader>
        <CardContent>
          {findings.length === 0 ? (
            <EmptyState
              title="No findings"
              description="This review did not surface any issues."
            />
          ) : (
            <FindingList findings={findings} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
