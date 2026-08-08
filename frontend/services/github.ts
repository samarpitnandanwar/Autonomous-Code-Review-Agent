import { apiClient } from "@/lib/api/client";
import type { Project } from "@/types/platform";
import type {
  GitHubAuthorizeResponse,
  GitHubBranchList,
  GitHubConnection,
  GitHubProjectConfig,
  GitHubRepository,
  GitHubRepositoryList,
} from "@/types/github";

export const githubService = {
  getConnection(): Promise<GitHubConnection> {
    return apiClient<GitHubConnection>("/api/v1/github/connection");
  },

  connect(): Promise<GitHubAuthorizeResponse> {
    return apiClient<GitHubAuthorizeResponse>("/api/v1/github/connect");
  },

  disconnect(): Promise<GitHubConnection> {
    return apiClient<GitHubConnection>("/api/v1/github/connection", {
      method: "DELETE",
    });
  },

  getRepositories(params?: {
    page?: number;
    per_page?: number;
    search?: string;
  }): Promise<GitHubRepositoryList> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.per_page) query.set("per_page", String(params.per_page));
    if (params?.search) query.set("search", params.search);
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<GitHubRepositoryList>(`/api/v1/github/repositories${suffix}`);
  },

  getRepository(owner: string, repo: string): Promise<GitHubRepository> {
    return apiClient<GitHubRepository>(
      `/api/v1/github/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`,
    );
  },

  getBranches(
    owner: string,
    repo: string,
    params?: { page?: number; per_page?: number },
  ): Promise<GitHubBranchList> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.per_page) query.set("per_page", String(params.per_page));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<GitHubBranchList>(
      `/api/v1/github/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/branches${suffix}`,
    );
  },

  createProject(input: GitHubProjectConfig): Promise<Project> {
    return apiClient<Project>("/api/v1/github/projects", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  refreshProject(projectId: string): Promise<Project> {
    return apiClient<Project>(`/api/v1/github/projects/${projectId}/refresh`, {
      method: "POST",
    });
  },
};
