import { Badge } from "@/components/ui/badge";
import {
  getOrganizationRoleLabel,
  getProjectRoleLabel,
} from "@/lib/organization-ui";
import type { OrganizationRole, ProjectRole } from "@/types/organization";
import { cn } from "@/lib/utils";

const orgRoleVariant: Record<
  OrganizationRole,
  "primary" | "warning" | "muted"
> = {
  OWNER: "primary",
  ADMIN: "warning",
  MEMBER: "muted",
};

const projectRoleVariant: Record<
  ProjectRole,
  "primary" | "warning" | "muted"
> = {
  PROJECT_ADMIN: "primary",
  PROJECT_REVIEWER: "warning",
  PROJECT_VIEWER: "muted",
};

export interface RoleBadgeProps {
  role: OrganizationRole | ProjectRole;
  className?: string;
}

export function RoleBadge({ role, className }: RoleBadgeProps) {
  const isProjectRole = role.startsWith("PROJECT_");
  const label = isProjectRole
    ? getProjectRoleLabel(role as ProjectRole)
    : getOrganizationRoleLabel(role as OrganizationRole);
  const variant = isProjectRole
    ? projectRoleVariant[role as ProjectRole]
    : orgRoleVariant[role as OrganizationRole];

  return (
    <Badge variant={variant} className={cn("font-medium", className)}>
      {label}
    </Badge>
  );
}
