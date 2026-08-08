import {
  AlertCircle,
  AlertOctagon,
  AlertTriangle,
  Info,
  ShieldAlert,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { FindingSeverity } from "@/lib/mock-data/types";
import { cn } from "@/lib/utils";

const severityConfig: Record<
  FindingSeverity,
  {
    label: string;
    icon: typeof AlertOctagon;
    badgeClass: string;
    tone: "danger" | "warning" | "primary" | "muted" | "default";
  }
> = {
  CRITICAL: {
    label: "Critical",
    icon: AlertOctagon,
    badgeClass: "border-danger/40 bg-danger/15 text-danger",
    tone: "danger",
  },
  HIGH: {
    label: "High",
    icon: ShieldAlert,
    badgeClass: "border-orange-500/40 bg-orange-500/15 text-orange-300",
    tone: "warning",
  },
  MEDIUM: {
    label: "Medium",
    icon: AlertTriangle,
    badgeClass: "border-warning/40 bg-warning/15 text-warning",
    tone: "warning",
  },
  LOW: {
    label: "Low",
    icon: AlertCircle,
    badgeClass: "border-primary/30 bg-primary/10 text-primary",
    tone: "primary",
  },
  INFO: {
    label: "Info",
    icon: Info,
    badgeClass: "border-border bg-surface text-muted",
    tone: "muted",
  },
};

export function FindingSeverityBadge({
  severity,
  className,
}: {
  severity: FindingSeverity;
  className?: string;
}) {
  const config = severityConfig[severity];
  const Icon = config.icon;

  return (
    <Badge className={cn("gap-1.5", config.badgeClass, className)}>
      <Icon className="size-3.5" aria-hidden />
      {config.label}
    </Badge>
  );
}

export { severityConfig };
