import { apiClient } from "@/lib/api/client";
import { getBackendBaseUrl } from "@/lib/api/config";
import { useAuthStore } from "@/store/auth-store";
import type {
  AnalyticsRange,
  ExportDataset,
  FindingTrendPoint,
  NamedCount,
  ProjectComparisonItem,
  QualityTrendPoint,
  ReportSummary,
  ReportsOverview,
  ReviewActivityPoint,
  ScoreBreakdown,
  SecurityAnalytics,
} from "@/types/analytics";

function buildQuery(params: {
  range?: AnalyticsRange;
  project_id?: string | null;
  start?: string | null;
  end?: string | null;
  dataset?: ExportDataset;
}): string {
  const query = new URLSearchParams();
  if (params.range) query.set("range", params.range);
  if (params.project_id) query.set("project_id", params.project_id);
  if (params.start) query.set("start", params.start);
  if (params.end) query.set("end", params.end);
  if (params.dataset) query.set("dataset", params.dataset);
  const suffix = query.toString();
  return suffix ? `?${suffix}` : "";
}

export const analyticsService = {
  getOverview(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
    start?: string | null;
    end?: string | null;
  }): Promise<ReportsOverview> {
    return apiClient<ReportsOverview>(
      `/api/v1/reports/overview${buildQuery(params ?? {})}`,
    );
  },

  getSummary(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
    start?: string | null;
    end?: string | null;
  }): Promise<ReportSummary> {
    return apiClient<ReportSummary>(
      `/api/v1/reports/summary${buildQuery(params ?? {})}`,
    );
  },

  getQualityTrend(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<QualityTrendPoint[]> {
    return apiClient(`/api/v1/reports/quality-trend${buildQuery(params ?? {})}`);
  },

  getReviewActivity(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<ReviewActivityPoint[]> {
    return apiClient(`/api/v1/reports/review-activity${buildQuery(params ?? {})}`);
  },

  getFindingTrend(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<FindingTrendPoint[]> {
    return apiClient(`/api/v1/reports/finding-trend${buildQuery(params ?? {})}`);
  },

  getSeverityDistribution(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<NamedCount[]> {
    return apiClient(
      `/api/v1/reports/severity-distribution${buildQuery(params ?? {})}`,
    );
  },

  getCategoryDistribution(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<NamedCount[]> {
    return apiClient(
      `/api/v1/reports/category-distribution${buildQuery(params ?? {})}`,
    );
  },

  getProjectComparison(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<ProjectComparisonItem[]> {
    return apiClient(
      `/api/v1/reports/project-comparison${buildQuery(params ?? {})}`,
    );
  },

  getScoreBreakdown(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<ScoreBreakdown> {
    return apiClient(`/api/v1/reports/score-breakdown${buildQuery(params ?? {})}`);
  },

  getSecurity(params?: {
    range?: AnalyticsRange;
    project_id?: string | null;
  }): Promise<SecurityAnalytics> {
    return apiClient(`/api/v1/reports/security${buildQuery(params ?? {})}`);
  },

  async downloadCsv(params: {
    dataset: ExportDataset;
    range?: AnalyticsRange;
    project_id?: string | null;
    start?: string | null;
    end?: string | null;
  }): Promise<void> {
    const token = useAuthStore.getState().accessToken;
    const response = await fetch(
      `${getBackendBaseUrl()}/api/v1/reports/export.csv${buildQuery(params)}`,
      {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        cache: "no-store",
      },
    );
    if (!response.ok) {
      throw new Error("Unable to export CSV.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = /filename="([^"]+)"/.exec(disposition);
    anchor.href = url;
    anchor.download = match?.[1] || "codeguardian-report.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
