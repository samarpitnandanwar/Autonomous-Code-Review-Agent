"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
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
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { projectService } from "@/services/projects";
import { reviewService } from "@/services/reviews";
import type { Project, Review } from "@/types/platform";

const reviewStatusTone = {
  queued: "muted",
  preparing: "warning",
  scanning: "warning",
  analyzing: "warning",
  aggregating: "warning",
  completed: "success",
  partial: "warning",
  failed: "danger",
  cancelled: "muted",
} as const;

export function ReviewsView() {
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [reviews, setReviews] = useState<Review[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState<string>("all");
  const [status, setStatus] = useState<string>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [reviewData, projectData] = await Promise.all([
        reviewService.listRecent({
          project_id: projectId === "all" ? undefined : projectId,
          status: status === "all" ? undefined : status,
          page_size: 50,
        }),
        projectService.list({ page_size: 100 }),
      ]);
      setReviews(reviewData.items);
      setProjects(projectData.items);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load reviews.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated, projectId, status]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Reviews</h1>
        <p className="mt-1 text-sm text-muted">
          Review history across your projects.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-3">
          <Select value={projectId} onValueChange={setProjectId}>
            <SelectTrigger>
              <SelectValue placeholder="Project" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All projects</SelectItem>
              {projects.map((project) => (
                <SelectItem key={project.id} value={project.id}>
                  {project.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={status} onValueChange={setStatus}>
            <SelectTrigger>
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All statuses</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
              <SelectItem value="running">Running</SelectItem>
              <SelectItem value="queued">Queued</SelectItem>
              <SelectItem value="failed">Failed</SelectItem>
              <SelectItem value="cancelled">Cancelled</SelectItem>
            </SelectContent>
          </Select>
          <Input disabled placeholder="Severity filter (Phase 6+)" />
        </CardContent>
      </Card>

      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : loading ? (
        <Skeleton className="h-64 w-full" />
      ) : reviews.length === 0 ? (
        <EmptyState
          title="No reviews yet"
          description="Run a review to see code quality insights."
          actionLabel="Go to projects"
          onAction={() => {
            router.push("/projects");
          }}
        />
      ) : (
        <Card>
          <CardContent className="pt-5">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Project</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Quality</TableHead>
                  <TableHead>Critical</TableHead>
                  <TableHead>High</TableHead>
                  <TableHead>Medium</TableHead>
                  <TableHead>Low</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {reviews.map((review) => (
                  <TableRow key={review.id}>
                    <TableCell>
                      <Link
                        href={`/reviews/${review.id}`}
                        className="font-medium hover:underline"
                      >
                        {review.project_name}
                      </Link>
                    </TableCell>
                    <TableCell className="text-muted">
                      {formatRelativeTime(review.created_at)}
                    </TableCell>
                    <TableCell>
                      <StatusBadge
                        label={review.status}
                        tone={reviewStatusTone[review.status]}
                      />
                    </TableCell>
                    <TableCell>
                      {review.quality_score?.toFixed(1) ?? "—"}
                    </TableCell>
                    <TableCell>{review.critical_count}</TableCell>
                    <TableCell>{review.high_count}</TableCell>
                    <TableCell>{review.medium_count}</TableCell>
                    <TableCell>{review.low_count}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      <div className="flex justify-end">
        <Button asChild variant="outline">
          <Link href="/projects">Open projects</Link>
        </Button>
      </div>
    </div>
  );
}
