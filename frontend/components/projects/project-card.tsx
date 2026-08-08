import Link from "next/link";

import { StatusBadge } from "@/components/ui/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { Project } from "@/types/platform";
import { cn, formatRelativeTime } from "@/lib/utils";

const statusTone = {
  healthy: "success",
  warning: "warning",
  critical: "danger",
  no_data: "muted",
} as const;

const statusLabel = {
  healthy: "Healthy",
  warning: "Warning",
  critical: "Critical",
  no_data: "No data",
} as const;

export interface ProjectCardProps {
  project?: Project;
  loading?: boolean;
  href?: string;
  className?: string;
}

export function ProjectCard({
  project,
  loading = false,
  href,
  className,
}: ProjectCardProps) {
  if (loading || !project) {
    return (
      <Card className={cn(className)}>
        <CardHeader>
          <Skeleton className="h-4 w-40" />
          <Skeleton className="mt-2 h-3 w-56" />
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-3/4" />
          <Skeleton className="h-8 w-24" />
        </CardContent>
      </Card>
    );
  }

  const content = (
    <>
      <CardHeader className="flex flex-row items-start justify-between gap-3 space-y-0">
        <div className="min-w-0">
          <CardTitle className="truncate text-base">{project.name}</CardTitle>
          <p className="mt-1 truncate font-mono text-xs text-muted">
            {project.repository_url ?? `${project.repository_provider} · local`}
          </p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <StatusBadge
            label={statusLabel[project.health]}
            tone={statusTone[project.health]}
          />
          {project.status === "archived" ? (
            <StatusBadge label="Archived" tone="muted" />
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap gap-2 text-xs">
          <span className="rounded-md border border-border bg-surface px-2 py-1 text-muted">
            {project.primary_language ?? "Unknown"}
          </span>
          <span className="rounded-md border border-border bg-surface px-2 py-1 text-muted">
            Quality{" "}
            {project.quality_score != null
              ? project.quality_score.toFixed(1)
              : "—"}
          </span>
          <span className="rounded-md border border-border bg-surface px-2 py-1 text-muted">
            Security{" "}
            {project.security_score != null ? `${project.security_score}%` : "—"}
          </span>
        </div>
        <div className="flex items-center justify-between text-xs text-muted">
          <span>
            Last review{" "}
            {project.last_review_at
              ? formatRelativeTime(project.last_review_at)
              : "never"}
          </span>
          <span>{project.open_issues} open issues</span>
        </div>
      </CardContent>
    </>
  );

  if (href) {
    return (
      <Link href={href} className="block transition-opacity hover:opacity-95">
        <Card className={cn("h-full", className)}>{content}</Card>
      </Link>
    );
  }

  return <Card className={cn(className)}>{content}</Card>;
}
