export type OrganizationRole = "OWNER" | "ADMIN" | "MEMBER";

export type ProjectRole =
  | "PROJECT_ADMIN"
  | "PROJECT_REVIEWER"
  | "PROJECT_VIEWER";

export type ProjectVisibility = "PRIVATE" | "ORGANIZATION";

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  role: OrganizationRole | null;
  created_by: string | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrganizationMembership {
  user_id: string;
  email: string;
  full_name: string;
  role: OrganizationRole;
  teams: string[];
  joined_at: string;
  status: string;
}

export interface Team {
  id: string;
  organization_id: string;
  name: string;
  slug: string;
  description: string | null;
  member_count: number;
  project_count: number;
  created_at: string;
  updated_at: string;
}

export interface TeamMembership {
  user_id: string;
  email: string;
  full_name: string;
  joined_at: string;
}

export interface Invitation {
  id: string;
  organization_id: string;
  email: string;
  role: OrganizationRole;
  expires_at: string;
  invited_by: string | null;
  accepted_at: string | null;
  revoked_at: string | null;
  created_at: string;
  accept_token?: string | null;
}

export interface AuditEvent {
  id: string;
  organization_id: string;
  actor_id: string | null;
  actor_name: string | null;
  action: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface OrganizationStats {
  members: number;
  teams: number;
  projects: number;
  reviews: number;
  quality_score: number | null;
  security_score: number | null;
  critical_findings: number;
}

export interface OrganizationDashboard {
  organization: Organization;
  stats: OrganizationStats;
  recent_activity: AuditEvent[];
}

export interface ProjectAccessTeamEntry {
  team_id: string;
  team_name: string;
  role: ProjectRole;
}

export interface ProjectAccessMemberEntry {
  user_id: string;
  email: string;
  full_name: string;
  role: ProjectRole;
}

export interface ProjectAccess {
  project_id: string;
  organization_id: string;
  visibility: ProjectVisibility;
  teams: ProjectAccessTeamEntry[];
  members: ProjectAccessMemberEntry[];
}

export interface SessionInfo {
  id: string;
  user_agent: string | null;
  ip_address: string | null;
  created_at: string;
  last_used_at: string | null;
  is_current: boolean;
}

export interface PaginatedMembers {
  items: OrganizationMembership[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaginatedTeams {
  items: Team[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaginatedInvitations {
  items: Invitation[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaginatedAuditEvents {
  items: AuditEvent[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface OrganizationCreateInput {
  name: string;
  slug?: string;
  description?: string;
}

export interface OrganizationUpdateInput {
  name?: string;
  description?: string;
}

export interface TeamCreateInput {
  name: string;
  slug?: string;
  description?: string;
}

export interface TeamUpdateInput {
  name?: string;
  description?: string;
}

export interface InvitationCreateInput {
  email: string;
  role: OrganizationRole;
}

export interface ProjectAccessUpdateInput {
  visibility?: ProjectVisibility;
  teams?: ProjectAccessTeamEntry[];
  members?: ProjectAccessMemberEntry[];
}

export interface InvitationAcceptResult {
  organization: Organization;
  membership: OrganizationMembership;
}
