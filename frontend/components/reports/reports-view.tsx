"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Download, Timer } from "lucide-react";

import { CategoryDistributionChart } from "@/components/charts/category-distribution-chart";
import { FindingTrendChart } from "@/components/charts/finding-trend-chart";
import { QualityTrendChart } from "@/components/charts/quality-trend-chart";
import { ReviewActivityChart } from "@/components/charts/review-activity-chart";
import { SeverityDistributionChart } from "@/components/charts/severity-distribution-chart";
import { MetricCard } from "@/components/dashboard/metric-card";
import { ProjectComparisonTable } from "@/components/reports/project-comparison-table";
import { QualityScorePanel } from "@/components/reviews/quality-score-panel";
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
import { ApiError } from "@/lib/api/config";
import { formatRelativeTime } from "@/lib/utils";
import { useAuth } from "@/hooks/use-auth";
import { analyticsService } from "@/services/analytics";
import { projectService } from "@/services/projects";
import type {
  AnalyticsRange,
  ExportDataset,
  ReportsOverview,
} from "@/types/analytics";
import type { Project } from "@/types/platform";

const RANGES: Array<{ value: AnalyticsRange; label: string }> = [
  { value: "7d", label: "Last 7 days" },
  { value: "30d", label: "Last 30 days" },
  { value: "90d", label: "Last 90 days" },
  { value: "6m", label: "Last 6 months" },
  { value: "12m", label: "Last 12 months" },
  { value: "custom", label: "Custom range" },
];

function formatDuration(seconds: number | null): string {
  if (seconds == null) return "—";
  if (seconds < 60) return `${Math.round(seconds)}s`;
  const minutes = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  return `${minutes}m ${rem}s`;
}

export function ReportsView({
  lockedProjectId,
  title = "Reports & Analytics",
  subtitle = "Track code quality, security, and review activity across your projects.",
}: {
  lockedProjectId?: string;
  title?: string;
  subtitle?: string;
}) {
  const { isAuthenticated, isInitialized } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const [projects, setProjects] = useState<Project[]>([]);
  const [overview, setOverview] = useState<ReportsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  const range = (searchParams.get("range") as AnalyticsRange) || "30d";
  const projectId = lockedProjectId || searchParams.get("project") || null;
  const start = searchParams.get("start");
  const end = searchParams.get("end");

  function updateParams(next: Record<string, string | null>) {
    const params = new URLSearchParams(searchParams.toString());
    for (const [key, value] of Object.entries(next)) {
      if (!value) params.delete(key);
      else params.set(key, value);
    }
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname);
  }

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [projectPage, data] = await Promise.all([
        lockedProjectId
          ? Promise.resolve({ items: [] as Project[] })
          : projectService.list({ page: 1, page_size: 100 }),
        analyticsService.getOverview({
          range,
          project_id: projectId,
          start,
          end,
        }),
      ]);
      if (!lockedProjectId) setProjects(projectPage.items);
      setOverview(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load reports.");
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
  }, [isInitialized, isAuthenticated, range, projectId, start, end, lockedProjectId]);

  const summaryCards = useMemo(() => {
    if (!overview) return [];
    const s = overview.summary;
    return [
      {
        title: "Overall Quality",
        value: s.overall_quality_score != null ? s.overall_quality_score.toFixed(1) : "—",
        icon: "quality" as const,
        status: "success" as const,
      },
      {
        title: "Reviews Completed",
        value: String(s.reviews_completed),
        icon: "reviews" as const,
      },
      {
        title: "Critical Findings",
        value: String(s.critical_findings),
        icon: "critical" as const,
        status: "danger" as const,
      },
      {
        title: "High Findings",
        value: String(s.high_findings),
        icon: "critical" as const,
        status: "warning" as const,
      },
      {
        title: "Security Score",
        value: s.security_score != null ? s.security_score.toFixed(1) : "—",
        icon: "quality" as const,
      },
      {
        title: "Avg Review Duration",
        value: formatDuration(s.average_review_duration_seconds),
        icon: Timer,
      },
    ];
  }, [overview]);

  async function handleExport(dataset: ExportDataset) {
    setExporting(true);
    try {
      await analyticsService.downloadCsv({
        dataset,
        range,
        project_id: projectId,
        start,
        end,
      });
      toast.success("CSV exported.");
    } catch {
      toast.error("Unable to export CSV.");
    } finally {
      setExporting(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-72" />
        <div className="grid gap-4 md:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-28 w-full" />
          ))}
        </div>
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  if (error) {
    return <ErrorState title="Unable to load reports" message={error} onRetry={() => void load()} />;
  }

  if (!overview) {
    return <EmptyState title="No review data available yet." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div>
          <h1 className={typography.pageTitle}>{title}</h1>
          <p className="mt-1 text-sm text-muted">{subtitle}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            className="h-10 rounded-md border border-border bg-surface px-3 text-sm"
            value={range}
            onChange={(event) =>
              updateParams({
                range: event.target.value,
                start: event.target.value === "custom" ? start : null,
                end: event.target.value === "custom" ? end : null,
              })
            }
            aria-label="Date range"
          >
            {RANGES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          {!lockedProjectId ? (
            <select
              className="h-10 rounded-md border border-border bg-surface px-3 text-sm"
              value={projectId ?? ""}
              onChange={(event) =>
                updateParams({ project: event.target.value || null })
              }
              aria-label="Project filter"
            >
              <option value="">All Projects</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          ) : null}
          {range === "custom" ? (
            <>
              <input
                type="date"
                className="h-10 rounded-md border border-border bg-surface px-3 text-sm"
                value={start ?? ""}
                onChange={(event) => updateParams({ start: event.target.value || null })}
                aria-label="Start date"
              />
              <input
                type="date"
                className="h-10 rounded-md border border-border bg-surface px-3 text-sm"
                value={end ?? ""}
                onChange={(event) => updateParams({ end: event.target.value || null })}
                aria-label="End date"
              />
            </>
          ) : null}
          <Button
            variant="outline"
            disabled={exporting}
            onClick={() => void handleExport("project_summary")}
          >
            <Download className="size-4" />
            Export CSV
          </Button>
        </div>
      </div>

      {!overview.summary.has_data ? (
        <EmptyState
          title="No review data available yet."
          description="Run a review to populate quality and finding analytics."
        />
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
        {summaryCards.map((card) => (
          <MetricCard
            key={card.title}
            title={card.title}
            value={card.value}
            icon={card.icon}
            status={card.status}
          />
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.2fr_1fr]">
        <QualityTrendChart data={overview.quality_trend} />
        <QualityScorePanel
          scores={{
            overall: overview.score_breakdown.overall,
            security: overview.score_breakdown.security,
            reliability: overview.score_breakdown.reliability,
            performance: overview.score_breakdown.performance,
            architecture: overview.score_breakdown.architecture,
            maintainability: overview.score_breakdown.maintainability,
            testing: overview.score_breakdown.testing,
          }}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <FindingTrendChart data={overview.finding_trend} />
        <SeverityDistributionChart data={overview.severity_distribution} />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <CategoryDistributionChart data={overview.category_distribution} />
        <ReviewActivityChart data={overview.review_activity} />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Security posture</CardTitle>
            <p className="text-xs text-muted">
              Based on findings categorized as Security
            </p>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-3">
            <div>
              <p className="text-xs text-muted">Security score</p>
              <p className="text-2xl font-semibold">
                {overview.security.security_score?.toFixed(1) ?? "—"}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted">Critical security</p>
              <p className="text-2xl font-semibold text-danger">
                {overview.security.critical_security_findings}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted">High security</p>
              <p className="text-2xl font-semibold">
                {overview.security.high_security_findings}
              </p>
            </div>
            {overview.security.security_findings_total === 0 ? (
              <p className="sm:col-span-3 text-sm text-muted">
                No security findings available.
              </p>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>AI vs static analysis</CardTitle>
            <p className="text-xs text-muted">
              Informational only — source does not imply accuracy
            </p>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-3">
            <div>
              <p className="text-xs text-muted">Static Analyzer</p>
              <p className="text-2xl font-semibold">
                {overview.source_contribution.static_analyzer}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted">AI Agent</p>
              <p className="text-2xl font-semibold">
                {overview.source_contribution.ai_agent}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted">AI unavailable reviews</p>
              <p className="text-2xl font-semibold">
                {overview.source_contribution.ai_unavailable_reviews}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      {!lockedProjectId ? (
        <Card>
          <CardHeader>
            <CardTitle>Project comparison</CardTitle>
          </CardHeader>
          <CardContent>
            <ProjectComparisonTable items={overview.project_comparison} />
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent reviews</CardTitle>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="outline"
              disabled={exporting}
              onClick={() => void handleExport("review_summary")}
            >
              Export reviews
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={exporting}
              onClick={() => void handleExport("finding_summary")}
            >
              Export findings
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {overview.recent_reviews.length === 0 ? (
            <EmptyState title="No review data available yet." />
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Project</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Quality</TableHead>
                    <TableHead>Critical</TableHead>
                    <TableHead>AI</TableHead>
                    <TableHead>Created</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {overview.recent_reviews.map((review) => (
                    <TableRow key={review.id}>
                      <TableCell>
                        <Link
                          href={`/reviews/${review.id}`}
                          className="text-primary hover:underline"
                        >
                          {review.project_name}
                        </Link>
                      </TableCell>
                      <TableCell>{review.status}</TableCell>
                      <TableCell>
                        {review.quality_score?.toFixed(1) ?? "—"}
                      </TableCell>
                      <TableCell>{review.critical_count}</TableCell>
                      <TableCell>
                        {review.ai_analysis_available
                          ? "Available"
                          : "Unavailable"}
                      </TableCell>
                      <TableCell>
                        {formatRelativeTime(review.created_at)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
