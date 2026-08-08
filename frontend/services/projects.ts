import { apiClient } from "@/lib/api/client";
import type {
  PaginatedActivity,
  PaginatedFindings,
  PaginatedProjects,
  PaginatedReviews,
  Project,
  ProjectCreateInput,
  ProjectUpdateInput,
  ReviewDetail,
  StartReviewInput,
} from "@/types/platform";

export const projectService = {
  list(params?: {
    search?: string;
    status?: string;
    provider?: string;
    language?: string;
    sort_by?: string;
    sort_dir?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedProjects> {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
    if (params?.status) query.set("status", params.status);
    if (params?.provider) query.set("provider", params.provider);
    if (params?.language) query.set("language", params.language);
    if (params?.sort_by) query.set("sort_by", params.sort_by);
    if (params?.sort_dir) query.set("sort_dir", params.sort_dir);
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedProjects>(`/api/v1/projects${suffix}`);
  },

  create(input: ProjectCreateInput): Promise<Project> {
    return apiClient<Project>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  get(projectId: string): Promise<Project> {
    return apiClient<Project>(`/api/v1/projects/${projectId}`);
  },

  update(projectId: string, input: ProjectUpdateInput): Promise<Project> {
    return apiClient<Project>(`/api/v1/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(input),
    });
  },

  archive(projectId: string): Promise<Project> {
    return apiClient<Project>(`/api/v1/projects/${projectId}/archive`, {
      method: "POST",
    });
  },

  restore(projectId: string): Promise<Project> {
    return apiClient<Project>(`/api/v1/projects/${projectId}/restore`, {
      method: "POST",
    });
  },

  remove(projectId: string, confirmationName: string): Promise<void> {
    return apiClient<void>(`/api/v1/projects/${projectId}`, {
      method: "DELETE",
      body: JSON.stringify({ confirmation_name: confirmationName }),
    });
  },

  listReviews(
    projectId: string,
    params?: { page?: number; page_size?: number },
  ): Promise<PaginatedReviews> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedReviews>(
      `/api/v1/projects/${projectId}/reviews${suffix}`,
    );
  },

  listFindings(
    projectId: string,
    params?: {
      severity?: string;
      category?: string;
      file?: string;
      page?: number;
      page_size?: number;
    },
  ): Promise<PaginatedFindings> {
    const query = new URLSearchParams();
    if (params?.severity) query.set("severity", params.severity);
    if (params?.category) query.set("category", params.category);
    if (params?.file) query.set("file", params.file);
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedFindings>(
      `/api/v1/projects/${projectId}/findings${suffix}`,
    );
  },

  listActivity(
    projectId: string,
    params?: { page?: number; page_size?: number },
  ): Promise<PaginatedActivity> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedActivity>(
      `/api/v1/projects/${projectId}/activity${suffix}`,
    );
  },

  startReview(
    projectId: string,
    input: StartReviewInput = {},
  ): Promise<ReviewDetail> {
    return apiClient<ReviewDetail>(
      `/api/v1/projects/${projectId}/reviews/start`,
      {
        method: "POST",
        body: JSON.stringify({
          branch: input.branch,
          categories: input.categories,
          with_sample_findings: input.with_sample_findings ?? true,
        }),
      },
    );
  },

  createDevReview(
    projectId: string,
    options?: { branch?: string; with_sample_findings?: boolean },
  ): Promise<ReviewDetail> {
    return this.startReview(projectId, {
      branch: options?.branch,
      with_sample_findings: options?.with_sample_findings ?? true,
    });
  },
};
