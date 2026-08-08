import { apiClient } from "@/lib/api/client";
import type {
  PaginatedReviews,
  ReviewDetail,
  ReviewFileContent,
  ReviewFileList,
} from "@/types/platform";

export const reviewService = {
  listRecent(params?: {
    project_id?: string;
    status?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedReviews> {
    const query = new URLSearchParams();
    if (params?.project_id) query.set("project_id", params.project_id);
    if (params?.status) query.set("status", params.status);
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedReviews>(`/api/v1/reviews/recent${suffix}`);
  },

  get(reviewId: string): Promise<ReviewDetail> {
    return apiClient<ReviewDetail>(`/api/v1/reviews/${reviewId}`);
  },

  getFindings(reviewId: string): Promise<ReviewDetail["findings"]> {
    return this.get(reviewId).then((review) => review.findings);
  },

  listFiles(reviewId: string): Promise<ReviewFileList> {
    return apiClient<ReviewFileList>(`/api/v1/reviews/${reviewId}/files`);
  },

  getFile(reviewId: string, filePath: string): Promise<ReviewFileContent> {
    const encoded = filePath
      .split("/")
      .map((segment) => encodeURIComponent(segment))
      .join("/");
    return apiClient<ReviewFileContent>(
      `/api/v1/reviews/${reviewId}/files/${encoded}`,
    );
  },

  cancel(reviewId: string): Promise<ReviewDetail> {
    return apiClient<ReviewDetail>(`/api/v1/reviews/${reviewId}/cancel`, {
      method: "POST",
    });
  },
};
