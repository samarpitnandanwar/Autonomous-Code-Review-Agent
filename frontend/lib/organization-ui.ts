import type {
  OrganizationRole,
  ProjectRole,
} from "@/types/organization";

export const ORGANIZATION_ROLE_LABELS: Record<OrganizationRole, string> = {
  OWNER: "Owner",
  ADMIN: "Admin",
  MEMBER: "Member",
};

export const PROJECT_ROLE_LABELS: Record<ProjectRole, string> = {
  PROJECT_ADMIN: "Project Admin",
  PROJECT_REVIEWER: "Project Reviewer",
  PROJECT_VIEWER: "Project Viewer",
};

export function getOrganizationRoleLabel(role: OrganizationRole): string {
  return ORGANIZATION_ROLE_LABELS[role];
}

export function getProjectRoleLabel(role: ProjectRole): string {
  return PROJECT_ROLE_LABELS[role];
}

export function formatOrganizationScore(score: number | null): string {
  return score != null ? score.toFixed(1) : "—";
}

export const ORGANIZATION_EMPTY_DASHBOARD_COPY = {
  noOrganizations: "No organizations yet",
  noMembers: "No members yet",
  noTeams: "No teams yet",
  noActivity: "No recent activity.",
  unauthorized: "You do not have access to this organization.",
} as const;
