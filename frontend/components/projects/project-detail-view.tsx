"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Play } from "lucide-react";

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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { projectService } from "@/services/projects";
import type { Project, Review } from "@/types/platform";

const reviewStatusTone = {
  queued: "muted",
  running: "warning",
  completed: "success",
  failed: "danger",
  cancelled: "muted",
} as const;

const healthTone = {
  healthy: "success",
  at_risk: "warning",
  critical: "danger",
  inactive: "muted",
} as const;

export function ProjectDetailView() {
  const params = useParams<{ projectId: string }>();
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [projectData, reviewData] = await Promise.all([
        projectService.get(params.projectId),
        projectService.listReviews(params.projectId, { page_size: 20 }),
      ]);
      setProject(projectData);
      setReviews(reviewData.items);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load project.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && params.projectId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated, params.projectId]);

  async function startDevReview() {
    setStarting(true);
    try {
      const review = await projectService.createDevReview(params.projectId, {
        with_sample_findings: true,
      });
      toast.success("Development review created", {
        description: "AI review engine arrives in Phase 6.",
      });
      router.push(`/reviews/${review.id}`);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to start review.",
      );
    } finally {
      setStarting(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !project) {
    return (
      <ErrorState
        title="Project not found"
        message={error ?? "This project is unavailable."}
        onRetry={() => void load()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-3">
          <Button asChild variant="ghost" size="sm" className="-ml-2 w-fit">
            <Link href="/projects">
              <ArrowLeft className="size-4" />
              Projects
            </Link>
          </Button>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className={typography.pageTitle}>{project.name}</h1>
            <StatusBadge
              label={project.health.replace("_", " ")}
              tone={healthTone[project.health]}
            />
          </div>
          <p className="max-w-2xl text-sm text-muted">
            {project.description || "No description provided."}
          </p>
        </div>
        <Button onClick={() => void startDevReview()} disabled={starting}>
          <Play className="size-4" />
          {starting ? "Starting..." : "Start Review"}
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Card>
          <CardHeader>
            <CardTitle>Repository</CardTitle>
          </CardHeader>
          <CardContent className="font-mono text-sm text-muted">
            {project.repository_url ?? project.repository_provider}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Branch</CardTitle>
          </CardHeader>
          <CardContent className="font-mono text-sm">{project.default_branch}</CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Language</CardTitle>
          </CardHeader>
          <CardContent className="text-sm">
            {project.primary_language ?? "—"}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Quality score</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">
            {project.quality_score?.toFixed(1) ?? "—"}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Last review</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted">
            {project.last_review_at
              ? formatRelativeTime(project.last_review_at)
              : "Never"}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Open issues</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">
            {project.open_issues}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Security score</CardTitle>
          </CardHeader>
          <CardContent className="text-2xl font-semibold">
            {project.security_score != null ? `${project.security_score}%` : "—"}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Review history</CardTitle>
          <p className="text-xs text-muted">
            Start Review creates a development sample until Phase 6 AI engine lands.
          </p>
        </CardHeader>
        <CardContent>
          {reviews.length === 0 ? (
            <EmptyState
              title="No reviews yet"
              description="Run a review to see code quality insights."
              actionLabel="Start Review"
              onAction={() => void startDevReview()}
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Status</TableHead>
                  <TableHead>Branch</TableHead>
                  <TableHead>Quality</TableHead>
                  <TableHead>Findings</TableHead>
                  <TableHead>When</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {reviews.map((review) => (
                  <TableRow key={review.id}>
                    <TableCell>
                      <Link
                        href={`/reviews/${review.id}`}
                        className="inline-flex"
                      >
                        <StatusBadge
                          label={review.status}
                          tone={reviewStatusTone[review.status]}
                        />
                      </Link>
                    </TableCell>
                    <TableCell className="font-mono text-xs">
                      {review.branch}
                    </TableCell>
                    <TableCell>
                      {review.quality_score?.toFixed(1) ?? "—"}
                    </TableCell>
                    <TableCell>
                      {review.findings_count}
                      {review.critical_count > 0
                        ? ` · ${review.critical_count} critical`
                        : ""}
                    </TableCell>
                    <TableCell className="text-muted">
                      {formatRelativeTime(review.created_at)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
