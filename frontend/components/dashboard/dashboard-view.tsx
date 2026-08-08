"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FolderGit2, Plus } from "lucide-react";

import { DashboardGreeting } from "@/components/dashboard/dashboard-greeting";
import { MetricCard } from "@/components/dashboard/metric-card";
import { ProjectCard } from "@/components/projects/project-card";
import { QualityTrendChart } from "@/components/charts/quality-trend-chart";
import { ReviewActivityChart } from "@/components/charts/review-activity-chart";
import { IssueDistributionChart } from "@/components/charts/issue-distribution-chart";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { StatusBadge } from "@/components/ui/status-badge";
import { Skeleton } from "@/components/ui/skeleton";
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
import { dashboardService } from "@/services/dashboard";
import type { DashboardSummary } from "@/types/platform";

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

export function DashboardView() {
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const summary = await dashboardService.getSummary();
      setData(summary);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load dashboard. Please try again.",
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
  }, [isInitialized, isAuthenticated]);

  if (!isInitialized || loading) {
    return (
      <div className="space-y-8">
        <Skeleton className="h-10 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <MetricCard key={index} title="" value="" loading />
          ))}
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-64 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorState title="Dashboard unavailable" message={error} onRetry={() => void load()} />;
  }

  if (!data) {
    return null;
  }

  const metrics = [
    {
      title: "Projects",
      value: String(data.total_projects),
      description: "Active workspaces",
      icon: "projects" as const,
      status: "default" as const,
    },
    {
      title: "Reviews",
      value: String(data.total_reviews),
      description: "Completed analyses",
      icon: "reviews" as const,
      status: "success" as const,
    },
    {
      title: "Critical Issues",
      value: String(data.critical_issues),
      description: "Across completed reviews",
      icon: "critical" as const,
      status: "danger" as const,
    },
    {
      title: "Quality Score",
      value:
        data.average_quality_score != null
          ? data.average_quality_score.toFixed(1)
          : "—",
      description: "Platform average",
      icon: "quality" as const,
      status: "success" as const,
    },
  ];

  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <DashboardGreeting />
        <Button asChild>
          <Link href="/projects">
            <Plus className="size-4" />
            New project
          </Link>
        </Button>
      </header>

      <section
        aria-label="Key metrics"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {metrics.map((metric) => (
          <MetricCard key={metric.title} {...metric} />
        ))}
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className={typography.sectionTitle}>Recent projects</h2>
            <Button asChild variant="ghost" size="sm">
              <Link href="/projects">View all</Link>
            </Button>
          </div>
          {data.recent_projects.length === 0 ? (
            <EmptyState
              icon={FolderGit2}
              title="No projects yet"
              description="Create your first project to start reviewing code."
              actionLabel="Create project"
              onAction={() => {
                router.push("/projects");
              }}
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {data.recent_projects.map((project) => (
                <ProjectCard
                  key={project.id}
                  project={project}
                  href={`/projects/${project.id}`}
                />
              ))}
            </div>
          )}
        </div>
        {data.issue_distribution.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle>Issue distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <EmptyState
                title="No findings yet"
                description="Run a review to see issue categories."
                className="border-0 bg-transparent px-0 py-8"
              />
            </CardContent>
          </Card>
        ) : (
          <IssueDistributionChart data={data.issue_distribution} />
        )}
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        {data.quality_trend.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle>Quality trend</CardTitle>
            </CardHeader>
            <CardContent>
              <EmptyState
                title="No review data yet"
                description="Run your first review to see quality trends."
                className="border-0 bg-transparent px-0 py-8"
              />
            </CardContent>
          </Card>
        ) : (
          <QualityTrendChart data={data.quality_trend} />
        )}
        {data.review_activity.length === 0 ? (
          <Card>
            <CardHeader>
              <CardTitle>Review activity</CardTitle>
            </CardHeader>
            <CardContent>
              <EmptyState
                title="No activity yet"
                description="Reviews you start will appear here."
                className="border-0 bg-transparent px-0 py-8"
              />
            </CardContent>
          </Card>
        ) : (
          <ReviewActivityChart data={data.review_activity} />
        )}
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Recent reviews</CardTitle>
            <p className="text-xs text-muted">Latest analysis runs</p>
          </CardHeader>
          <CardContent>
            {data.recent_reviews.length === 0 ? (
              <EmptyState
                title="No reviews yet"
                description="Run a review to see code quality insights."
              />
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Project</TableHead>
                    <TableHead>Branch</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Quality</TableHead>
                    <TableHead>Findings</TableHead>
                    <TableHead>When</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.recent_reviews.map((review) => (
                    <TableRow key={review.id}>
                      <TableCell>
                        <Link
                          href={`/reviews/${review.id}`}
                          className="font-medium text-text hover:underline"
                        >
                          {review.project_name}
                        </Link>
                      </TableCell>
                      <TableCell className="font-mono text-xs text-muted">
                        {review.branch}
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

        <Card>
          <CardHeader>
            <CardTitle>Activity</CardTitle>
            <p className="text-xs text-muted">Recent workspace events</p>
          </CardHeader>
          <CardContent>
            {data.activity.length === 0 ? (
              <p className="text-sm text-muted">No recent activity.</p>
            ) : (
              <ul className="space-y-4">
                {data.activity.map((item) => (
                  <li key={item.id} className="border-l border-border pl-3">
                    <p className="text-sm font-medium text-text">{item.title}</p>
                    <p className="text-xs text-muted">{item.description}</p>
                    <p className="mt-1 text-[11px] text-muted">
                      {formatRelativeTime(item.timestamp)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
