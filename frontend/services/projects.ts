import { apiClient } from "@/lib/api/client";
import type {
  PaginatedProjects,
  PaginatedReviews,
  Project,
  ProjectCreateInput,
  ReviewDetail,
} from "@/types/platform";

export const projectService = {
  list(params?: {
    search?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedProjects> {
    const query = new URLSearchParams();
    if (params?.search) query.set("search", params.search);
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

  createDevReview(
    projectId: string,
    options?: { branch?: string; with_sample_findings?: boolean },
  ): Promise<ReviewDetail> {
    return apiClient<ReviewDetail>(`/api/v1/projects/${projectId}/reviews/dev`, {
      method: "POST",
      body: JSON.stringify({
        branch: options?.branch,
        with_sample_findings: options?.with_sample_findings ?? true,
      }),
    });
  },
};
