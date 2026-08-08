import type { LucideIcon } from "lucide-react";
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  FolderGit2,
  Gauge,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

const iconMap = {
  projects: FolderGit2,
  reviews: ShieldCheck,
  critical: ShieldAlert,
  quality: Gauge,
} as const;

export interface MetricCardProps {
  title: string;
  value: string;
  description?: string;
  trend?: string;
  trendDirection?: "up" | "down" | "neutral";
  icon?: keyof typeof iconMap | LucideIcon;
  status?: "success" | "warning" | "danger" | "default";
  loading?: boolean;
  className?: string;
}

export function MetricCard({
  title,
  value,
  description,
  trend,
  trendDirection = "neutral",
  icon = "projects",
  status = "default",
  loading = false,
  className,
}: MetricCardProps) {
  if (loading) {
    return (
      <Card className={cn(className)}>
        <CardHeader>
          <Skeleton className="h-4 w-24" />
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-8 w-20" />
          <Skeleton className="h-3 w-32" />
        </CardContent>
      </Card>
    );
  }

  const Icon =
    typeof icon === "string" ? iconMap[icon] : (icon as LucideIcon);
  const TrendIcon =
    trendDirection === "up"
      ? ArrowUpRight
      : trendDirection === "down"
        ? ArrowDownRight
        : ArrowRight;

  return (
    <Card className={cn(className)}>
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div>
          <CardTitle className="text-muted">{title}</CardTitle>
          {description ? (
            <p className="mt-1 text-xs text-muted">{description}</p>
          ) : null}
        </div>
        <div
          className={cn(
            "flex size-9 items-center justify-center rounded-md border border-border bg-surface",
            {
              "text-primary": status === "default",
              "text-success": status === "success",
              "text-warning": status === "warning",
              "text-danger": status === "danger",
            },
          )}
        >
          <Icon className="size-4" aria-hidden />
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-3xl font-semibold tracking-tight text-text">{value}</p>
        {trend ? (
          <p
            className={cn("mt-2 inline-flex items-center gap-1 text-xs", {
              "text-success": trendDirection === "up",
              "text-danger": trendDirection === "down",
              "text-muted": trendDirection === "neutral",
            })}
          >
            <TrendIcon className="size-3.5" aria-hidden />
            {trend}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
