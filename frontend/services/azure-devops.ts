import { apiClient } from "@/lib/api/client";
import type { Project } from "@/types/platform";
import type {
  AzureBranch,
  AzureDevOpsAuthorizeResponse,
  AzureDevOpsConnection,
  AzureOrganization,
  AzureProject,
  AzureProjectConfig,
  AzureRepository,
} from "@/types/azure-devops";

export const azureDevOpsService = {
  getConnection(): Promise<AzureDevOpsConnection> {
    return apiClient<AzureDevOpsConnection>("/api/v1/azure-devops/connection");
  },

  connect(): Promise<AzureDevOpsAuthorizeResponse> {
    return apiClient<AzureDevOpsAuthorizeResponse>("/api/v1/azure-devops/connect");
  },

  disconnect(): Promise<AzureDevOpsConnection> {
    return apiClient<AzureDevOpsConnection>("/api/v1/azure-devops/connection", {
      method: "DELETE",
    });
  },

  getOrganizations(): Promise<{ items: AzureOrganization[] }> {
    return apiClient<{ items: AzureOrganization[] }>(
      "/api/v1/azure-devops/organizations",
    );
  },

  getProjects(
    organization: string,
    params?: { top?: number; skip?: number; search?: string },
  ): Promise<{ items: AzureProject[]; top: number; skip: number; has_more: boolean }> {
    const query = new URLSearchParams();
    if (params?.top) query.set("top", String(params.top));
    if (params?.skip) query.set("skip", String(params.skip));
    if (params?.search) query.set("search", params.search);
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient(
      `/api/v1/azure-devops/organizations/${encodeURIComponent(organization)}/projects${suffix}`,
    );
  },

  getRepositories(
    organization: string,
    project: string,
    params?: { search?: string },
  ): Promise<{ items: AzureRepository[] }> {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient(
      `/api/v1/azure-devops/organizations/${encodeURIComponent(organization)}/projects/${encodeURIComponent(project)}/repositories${suffix}`,
    );
  },

  getBranches(
    organization: string,
    project: string,
    repositoryId: string,
  ): Promise<{ items: AzureBranch[] }> {
    return apiClient(
      `/api/v1/azure-devops/organizations/${encodeURIComponent(organization)}/projects/${encodeURIComponent(project)}/repositories/${encodeURIComponent(repositoryId)}/branches`,
    );
  },

  createProject(input: AzureProjectConfig): Promise<Project> {
    return apiClient<Project>("/api/v1/azure-devops/projects", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  refreshProject(projectId: string): Promise<Project> {
    return apiClient<Project>(
      `/api/v1/azure-devops/projects/${projectId}/refresh`,
      { method: "POST" },
    );
  },
};
