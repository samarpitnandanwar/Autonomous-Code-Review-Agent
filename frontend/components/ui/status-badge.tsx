import * as React from "react";

import { Badge, type BadgeProps } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

type StatusTone = "success" | "warning" | "danger" | "default" | "muted";

const toneMap: Record<StatusTone, BadgeProps["variant"]> = {
  success: "success",
  warning: "warning",
  danger: "danger",
  default: "primary",
  muted: "muted",
};

export interface StatusBadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  label: string;
  tone?: StatusTone;
  withDot?: boolean;
}

export function StatusBadge({
  label,
  tone = "default",
  withDot = true,
  className,
  ...props
}: StatusBadgeProps) {
  return (
    <Badge
      variant={toneMap[tone]}
      className={cn("gap-1.5", className)}
      {...props}
    >
      {withDot ? (
        <span
          aria-hidden
          className={cn("size-1.5 rounded-full", {
            "bg-success": tone === "success",
            "bg-warning": tone === "warning",
            "bg-danger": tone === "danger",
            "bg-primary": tone === "default",
            "bg-muted": tone === "muted",
          })}
        />
      ) : null}
      {label}
    </Badge>
  );
}
