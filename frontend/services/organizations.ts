import { apiClient } from "@/lib/api/client";
import type {
  AuditEvent,
  Invitation,
  InvitationAcceptResult,
  InvitationCreateInput,
  Organization,
  OrganizationCreateInput,
  OrganizationDashboard,
  OrganizationMembership,
  OrganizationUpdateInput,
  PaginatedAuditEvents,
  PaginatedInvitations,
  PaginatedMembers,
  PaginatedTeams,
  ProjectAccess,
  ProjectAccessUpdateInput,
  SessionInfo,
  Team,
  TeamCreateInput,
  TeamMembership,
  TeamUpdateInput,
} from "@/types/organization";

export const organizationService = {
  listOrganizations(): Promise<Organization[]> {
    return apiClient<Organization[]>("/api/v1/organizations");
  },

  createOrganization(input: OrganizationCreateInput): Promise<Organization> {
    return apiClient<Organization>("/api/v1/organizations", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  getOrganization(organizationId: string): Promise<Organization> {
    return apiClient<Organization>(`/api/v1/organizations/${organizationId}`);
  },

  updateOrganization(
    organizationId: string,
    input: OrganizationUpdateInput,
  ): Promise<Organization> {
    return apiClient<Organization>(`/api/v1/organizations/${organizationId}`, {
      method: "PATCH",
      body: JSON.stringify(input),
    });
  },

  getOrganizationDashboard(organizationId: string): Promise<OrganizationDashboard> {
    return apiClient<OrganizationDashboard>(
      `/api/v1/organizations/${organizationId}/dashboard`,
    );
  },

  listMembers(
    organizationId: string,
    params?: { page?: number; page_size?: number },
  ): Promise<PaginatedMembers> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedMembers>(
      `/api/v1/organizations/${organizationId}/members${suffix}`,
    );
  },

  updateMemberRole(
    organizationId: string,
    userId: string,
    role: OrganizationMembership["role"],
  ): Promise<OrganizationMembership> {
    return apiClient<OrganizationMembership>(
      `/api/v1/organizations/${organizationId}/members/${userId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ role }),
      },
    );
  },

  removeMember(organizationId: string, userId: string): Promise<void> {
    return apiClient<void>(
      `/api/v1/organizations/${organizationId}/members/${userId}`,
      { method: "DELETE" },
    );
  },

  transferOwnership(
    organizationId: string,
    newOwnerUserId: string,
  ): Promise<OrganizationMembership> {
    return apiClient<OrganizationMembership>(
      `/api/v1/organizations/${organizationId}/transfer-ownership`,
      {
        method: "POST",
        body: JSON.stringify({ new_owner_user_id: newOwnerUserId }),
      },
    );
  },

  listTeams(
    organizationId: string,
    params?: { page?: number; page_size?: number },
  ): Promise<PaginatedTeams> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedTeams>(
      `/api/v1/organizations/${organizationId}/teams${suffix}`,
    );
  },

  createTeam(organizationId: string, input: TeamCreateInput): Promise<Team> {
    return apiClient<Team>(`/api/v1/organizations/${organizationId}/teams`, {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  updateTeam(
    organizationId: string,
    teamId: string,
    input: TeamUpdateInput,
  ): Promise<Team> {
    return apiClient<Team>(
      `/api/v1/organizations/${organizationId}/teams/${teamId}`,
      {
        method: "PATCH",
        body: JSON.stringify(input),
      },
    );
  },

  deleteTeam(organizationId: string, teamId: string): Promise<void> {
    return apiClient<void>(
      `/api/v1/organizations/${organizationId}/teams/${teamId}`,
      { method: "DELETE" },
    );
  },

  listTeamMembers(
    organizationId: string,
    teamId: string,
  ): Promise<TeamMembership[]> {
    return apiClient<TeamMembership[]>(
      `/api/v1/organizations/${organizationId}/teams/${teamId}/members`,
    );
  },

  addTeamMember(
    organizationId: string,
    teamId: string,
    userId: string,
  ): Promise<TeamMembership> {
    return apiClient<TeamMembership>(
      `/api/v1/organizations/${organizationId}/teams/${teamId}/members`,
      {
        method: "POST",
        body: JSON.stringify({ user_id: userId }),
      },
    );
  },

  removeTeamMember(
    organizationId: string,
    teamId: string,
    userId: string,
  ): Promise<void> {
    return apiClient<void>(
      `/api/v1/organizations/${organizationId}/teams/${teamId}/members/${userId}`,
      { method: "DELETE" },
    );
  },

  createInvitation(
    organizationId: string,
    input: InvitationCreateInput,
  ): Promise<Invitation> {
    return apiClient<Invitation>(
      `/api/v1/organizations/${organizationId}/invitations`,
      {
        method: "POST",
        body: JSON.stringify(input),
      },
    );
  },

  listInvitations(
    organizationId: string,
    params?: { page?: number; page_size?: number },
  ): Promise<PaginatedInvitations> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedInvitations>(
      `/api/v1/organizations/${organizationId}/invitations${suffix}`,
    );
  },

  revokeInvitation(
    organizationId: string,
    invitationId: string,
  ): Promise<void> {
    return apiClient<void>(
      `/api/v1/organizations/${organizationId}/invitations/${invitationId}`,
      { method: "DELETE" },
    );
  },

  acceptInvitation(token: string): Promise<InvitationAcceptResult> {
    return apiClient<InvitationAcceptResult>(
      `/api/v1/invitations/${encodeURIComponent(token)}/accept`,
      { method: "POST" },
    );
  },

  listActivity(
    organizationId: string,
    params?: {
      page?: number;
      page_size?: number;
      actor_id?: string;
      action?: string;
      start?: string;
      end?: string;
    },
  ): Promise<PaginatedAuditEvents> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    if (params?.actor_id) query.set("actor_id", params.actor_id);
    if (params?.action) query.set("action", params.action);
    if (params?.start) query.set("start", params.start);
    if (params?.end) query.set("end", params.end);
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedAuditEvents>(
      `/api/v1/organizations/${organizationId}/activity${suffix}`,
    );
  },

  getProjectAccess(projectId: string): Promise<ProjectAccess> {
    return apiClient<ProjectAccess>(`/api/v1/projects/${projectId}/access`);
  },

  updateProjectAccess(
    projectId: string,
    input: ProjectAccessUpdateInput,
  ): Promise<ProjectAccess> {
    return apiClient<ProjectAccess>(`/api/v1/projects/${projectId}/access`, {
      method: "PUT",
      body: JSON.stringify(input),
    });
  },

  listSessions(): Promise<SessionInfo[]> {
    return apiClient<SessionInfo[]>("/api/v1/auth/sessions");
  },

  revokeSession(sessionId: string): Promise<{ message: string }> {
    return apiClient<{ message: string }>(
      `/api/v1/auth/sessions/${sessionId}`,
      { method: "DELETE" },
    );
  },
};
