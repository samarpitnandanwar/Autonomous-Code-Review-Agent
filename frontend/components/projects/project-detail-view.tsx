"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Play, Settings2 } from "lucide-react";

import {
  ProjectForm,
  formValuesToCreateInput,
  type ProjectFormValues,
} from "@/components/projects/project-form";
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Modal } from "@/components/ui/modal";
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { azureDevOpsService } from "@/services/azure-devops";
import { githubService } from "@/services/github";
import { projectService } from "@/services/projects";
import type {
  Project,
  ProjectActivity,
  Review,
  ReviewFinding,
} from "@/types/platform";
import { REVIEW_CATEGORIES } from "@/types/platform";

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

const healthTone = {
  healthy: "success",
  warning: "warning",
  critical: "danger",
  no_data: "muted",
} as const;

export function ProjectDetailView() {
  const params = useParams<{ projectId: string }>();
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [findings, setFindings] = useState<ReviewFinding[]>([]);
  const [activity, setActivity] = useState<ProjectActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editOpen, setEditOpen] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [starting, setStarting] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([
    ...REVIEW_CATEGORIES,
  ]);
  const [severityFilter, setSeverityFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [fileFilter, setFileFilter] = useState("");

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [projectData, reviewData, findingData, activityData] =
        await Promise.all([
          projectService.get(params.projectId),
          projectService.listReviews(params.projectId, { page_size: 50 }),
          projectService.listFindings(params.projectId, { page_size: 50 }),
          projectService.listActivity(params.projectId, { page_size: 30 }),
        ]);
      setProject(projectData);
      setReviews(reviewData.items);
      setFindings(findingData.items);
      setActivity(activityData.items);
      setSelectedCategories(projectData.enabled_categories);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load project.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function refreshGitHub() {
    setRefreshing(true);
    try {
      const updated =
        project?.repository_provider === "azure_devops"
          ? await azureDevOpsService.refreshProject(params.projectId)
          : await githubService.refreshProject(params.projectId);
      setProject(updated);
      toast.success("Repository metadata refreshed.");
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to refresh repository metadata.",
      );
    } finally {
      setRefreshing(false);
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

  async function onEdit(values: ProjectFormValues) {
    setSubmitting(true);
    try {
      const updated = await projectService.update(
        params.projectId,
        formValuesToCreateInput(values),
      );
      setProject(updated);
      toast.success("Project updated");
      setEditOpen(false);
      void load();
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to update project.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function startReview() {
    setStarting(true);
    try {
      const review = await projectService.startReview(params.projectId, {
        categories: selectedCategories,
        with_sample_findings: false,
      });
      toast.success("Review queued", {
        description: "The worker is analyzing your uploaded source.",
      });
      setReviewOpen(false);
      router.push(`/reviews/${review.id}`);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to start review.",
      );
    } finally {
      setStarting(false);
    }
  }

  async function applyFindingFilters() {
    try {
      const result = await projectService.listFindings(params.projectId, {
        severity: severityFilter === "all" ? undefined : severityFilter,
        category: categoryFilter === "all" ? undefined : categoryFilter,
        file: fileFilter || undefined,
        page_size: 50,
      });
      setFindings(result.items);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to filter findings.",
      );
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
            <StatusBadge
              label={project.status}
              tone={project.status === "archived" ? "muted" : "success"}
            />
          </div>
          <p className="max-w-2xl text-sm text-muted">
            {project.description || "No description provided."}
          </p>
          <div className="flex flex-wrap gap-3 text-xs text-muted">
            <span className="font-mono">
              {project.repository_url ?? "No repository URL"}
            </span>
            <span>·</span>
            <span>{project.repository_provider}</span>
            <span>·</span>
            <span className="font-mono">{project.default_branch}</span>
            <span>·</span>
            <span>{project.provider_status}</span>
            {project.last_analyzed_commit ? (
              <>
                <span>·</span>
                <span className="font-mono">
                  Last commit {project.last_analyzed_commit.slice(0, 7)}
                </span>
              </>
            ) : null}
            {project.repository_provider === "azure_devops" &&
            project.azure_organization ? (
              <>
                <span>·</span>
                <span>
                  {project.azure_organization}/{project.azure_project}/
                  {project.azure_repository_name}
                </span>
              </>
            ) : null}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {(project.repository_provider === "github" ||
            project.repository_provider === "azure_devops") &&
          project.repository_url ? (
            <Button asChild variant="outline">
              <a
                href={project.repository_url}
                target="_blank"
                rel="noreferrer"
              >
                {project.repository_provider === "azure_devops"
                  ? "Open Azure DevOps"
                  : "Open GitHub"}
              </a>
            </Button>
          ) : null}
          {project.repository_provider === "github" ||
          project.repository_provider === "azure_devops" ? (
            <Button
              variant="outline"
              onClick={() => void refreshGitHub()}
              disabled={refreshing}
            >
              {refreshing ? "Refreshing…" : "Refresh Repository"}
            </Button>
          ) : null}
          <Button variant="outline" onClick={() => setEditOpen(true)}>
            Edit
          </Button>
          <Button asChild variant="outline">
            <Link href={`/projects/${project.id}/analytics`}>
              Analytics
            </Link>
          </Button>
          <Button asChild variant="outline">
            <Link href={`/projects/${project.id}/settings`}>
              <Settings2 className="size-4" />
              Settings
            </Link>
          </Button>
          <Button
            onClick={() => setReviewOpen(true)}
            disabled={project.status === "archived"}
          >
            <Play className="size-4" />
            Start Review
          </Button>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <StatCard
          title="Quality score"
          value={project.quality_score?.toFixed(1) ?? "—"}
        />
        <StatCard title="Open issues" value={String(project.open_issues)} />
        <StatCard
          title="Security issues"
          value={String(project.security_issues)}
        />
        <StatCard
          title="Last review"
          value={
            project.last_review_at
              ? formatRelativeTime(project.last_review_at)
              : "Never"
          }
        />
        <StatCard title="Total reviews" value={String(project.total_reviews)} />
      </div>

      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="reviews">Reviews</TabsTrigger>
          <TabsTrigger value="findings">Findings</TabsTrigger>
          <TabsTrigger value="activity">Activity</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Workspace overview</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 text-sm text-muted md:grid-cols-2">
              <p>
                Language:{" "}
                <span className="text-text">
                  {project.primary_language ?? "—"}
                </span>
              </p>
              <p>
                Default severity:{" "}
                <span className="text-text">{project.default_severity}</span>
              </p>
              <p className="md:col-span-2">
                Enabled categories:{" "}
                <span className="text-text">
                  {project.enabled_categories.join(", ")}
                </span>
              </p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="reviews">
          <Card>
            <CardHeader>
              <CardTitle>Review history</CardTitle>
              <p className="text-xs text-muted">
                Start Review creates a development sample until Phase 6.
              </p>
            </CardHeader>
            <CardContent>
              {reviews.length === 0 ? (
                <EmptyState
                  title="No reviews yet"
                  description="Run a review to see code quality insights."
                  actionLabel="Start Review"
                  onAction={() => setReviewOpen(true)}
                />
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Date</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Quality</TableHead>
                      <TableHead>Critical</TableHead>
                      <TableHead>High</TableHead>
                      <TableHead>Medium</TableHead>
                      <TableHead>Low</TableHead>
                      <TableHead>Action</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {reviews.map((review) => (
                      <TableRow key={review.id}>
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
                        <TableCell>
                          <Button asChild variant="ghost" size="sm">
                            <Link href={`/reviews/${review.id}`}>Open</Link>
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="findings" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Filters</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 md:grid-cols-4">
              <Select value={severityFilter} onValueChange={setSeverityFilter}>
                <SelectTrigger>
                  <SelectValue placeholder="Severity" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All severities</SelectItem>
                  <SelectItem value="CRITICAL">Critical</SelectItem>
                  <SelectItem value="HIGH">High</SelectItem>
                  <SelectItem value="MEDIUM">Medium</SelectItem>
                  <SelectItem value="LOW">Low</SelectItem>
                  <SelectItem value="INFO">Info</SelectItem>
                </SelectContent>
              </Select>
              <Select value={categoryFilter} onValueChange={setCategoryFilter}>
                <SelectTrigger>
                  <SelectValue placeholder="Category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All categories</SelectItem>
                  {REVIEW_CATEGORIES.map((category) => (
                    <SelectItem key={category} value={category}>
                      {category}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Input
                placeholder="File path"
                value={fileFilter}
                onChange={(event) => setFileFilter(event.target.value)}
              />
              <Button variant="outline" onClick={() => void applyFindingFilters()}>
                Apply
              </Button>
            </CardContent>
          </Card>
          {findings.length === 0 ? (
            <EmptyState
              title="No findings yet"
              description="Run a review to populate findings for this project."
            />
          ) : (
            <FindingList findings={findings} />
          )}
        </TabsContent>

        <TabsContent value="activity">
          <Card>
            <CardHeader>
              <CardTitle>Project activity</CardTitle>
            </CardHeader>
            <CardContent>
              {activity.length === 0 ? (
                <p className="text-sm text-muted">No recent activity.</p>
              ) : (
                <ul className="space-y-4">
                  {activity.map((item) => (
                    <li key={item.id} className="border-l border-border pl-3">
                      <p className="text-sm font-medium text-text">
                        {item.action.replaceAll("_", " ")}
                      </p>
                      <p className="text-xs text-muted">
                        {Object.keys(item.metadata).length
                          ? JSON.stringify(item.metadata)
                          : "—"}
                      </p>
                      <p className="mt-1 text-[11px] text-muted">
                        {formatRelativeTime(item.created_at)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <Modal
        open={editOpen}
        onOpenChange={setEditOpen}
        title="Edit project"
        description="Update project and repository metadata."
      >
        <ProjectForm
          initial={project}
          submitting={submitting}
          submitLabel="Save changes"
          onCancel={() => setEditOpen(false)}
          onSubmit={onEdit}
        />
      </Modal>

      <Modal
        open={reviewOpen}
        onOpenChange={setReviewOpen}
        title="Start review"
        description="Configure categories for this review. Analysis runs asynchronously via the review worker. GitHub projects pin a commit SHA before download; ZIP upload projects use the latest archive."
      >
        <div className="space-y-4">
          <div className="space-y-2">
            <Label className="normal-case tracking-normal text-sm">
              Categories
            </Label>
            <div className="grid gap-2 sm:grid-cols-2">
              {REVIEW_CATEGORIES.map((category) => {
                const checked = selectedCategories.includes(category);
                return (
                  <label
                    key={category}
                    className="flex items-center gap-2 rounded-md border border-border px-3 py-2 text-sm"
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => {
                        setSelectedCategories((current) =>
                          checked
                            ? current.filter((item) => item !== category)
                            : [...current, category],
                        );
                      }}
                    />
                    {category === "Bug" ? "Bug Detection" : category === "Quality" ? "Code Quality" : category}
                  </label>
                );
              })}
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setReviewOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => void startReview()}
              disabled={starting || selectedCategories.length === 0}
            >
              {starting ? "Queuing..." : "Start review"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

function StatCard({ title, value }: { title: string; value: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="text-2xl font-semibold">{value}</CardContent>
    </Card>
  );
}
