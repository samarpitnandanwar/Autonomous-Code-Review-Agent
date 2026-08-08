export type AnalyticsRange = "7d" | "30d" | "90d" | "6m" | "12m" | "custom";

export interface AnalyticsFilters {
  range: AnalyticsRange;
  projectId: string | null;
  start: string | null;
  end: string | null;
}

export interface ReportSummary {
  overall_quality_score: number | null;
  reviews_completed: number;
  reviews_failed: number;
  reviews_started: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
  info_findings: number;
  security_score: number | null;
  average_review_duration_seconds: number | null;
  projects_count: number;
  has_data: boolean;
  start_date: string;
  end_date: string;
  project_id: string | null;
}

export interface QualityTrendPoint {
  date: string;
  score: number;
}

export interface ReviewActivityPoint {
  date: string;
  started: number;
  completed: number;
  failed: number;
}

export interface FindingTrendPoint {
  date: string;
  critical: number;
  high: number;
  medium: number;
  low: number;
  info: number;
}

export interface NamedCount {
  name: string;
  value: number;
  color?: string | null;
}

export interface ScoreBreakdown {
  overall: number | null;
  security: number | null;
  reliability: number | null;
  performance: number | null;
  architecture: number | null;
  maintainability: number | null;
  testing: number | null;
}

export interface SecurityAnalytics {
  security_score: number | null;
  critical_security_findings: number;
  high_security_findings: number;
  security_findings_total: number;
  trend: FindingTrendPoint[];
}

export interface ProjectComparisonItem {
  project_id: string;
  project_name: string;
  quality_score: number | null;
  security_score: number | null;
  reviews_count: number;
  critical_count: number;
  high_count: number;
  last_review_at: string | null;
  health: string;
}

export interface HealthTrendPoint {
  date: string;
  health: "healthy" | "warning" | "critical" | "no_data";
  quality_score: number | null;
  critical_count: number;
}

export interface SourceContribution {
  static_analyzer: number;
  ai_agent: number;
  ai_unavailable_reviews: number;
}

export interface RecentReviewItem {
  id: string;
  project_id: string;
  project_name: string;
  status: string;
  branch: string;
  quality_score: number | null;
  critical_count: number;
  high_count: number;
  findings_count: number;
  ai_analysis_available: boolean;
  completed_at: string | null;
  created_at: string;
}

export interface ReportsOverview {
  summary: ReportSummary;
  quality_trend: QualityTrendPoint[];
  review_activity: ReviewActivityPoint[];
  finding_trend: FindingTrendPoint[];
  severity_distribution: NamedCount[];
  category_distribution: NamedCount[];
  score_breakdown: ScoreBreakdown;
  security: SecurityAnalytics;
  source_contribution: SourceContribution;
  project_comparison: ProjectComparisonItem[];
  health_trend: HealthTrendPoint[];
  recent_reviews: RecentReviewItem[];
}

export type ExportDataset =
  | "project_summary"
  | "review_summary"
  | "finding_summary";
