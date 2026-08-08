import { apiClient } from "@/lib/api/client";
import type { DashboardSummary, ActivityItem } from "@/types/platform";

export const dashboardService = {
  getSummary(): Promise<DashboardSummary> {
    return apiClient<DashboardSummary>("/api/v1/dashboard/summary");
  },

  getActivity(): Promise<ActivityItem[]> {
    return apiClient<ActivityItem[]>("/api/v1/dashboard/activity");
  },
};
