export type RepositoryProvider = "github" | "azure_devops" | "upload";
export type ProjectLifecycleStatus = "active" | "archived";
export type ProjectHealthStatus =
  | "healthy"
  | "at_risk"
  | "critical"
  | "inactive";
export type ReviewStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";
export type FindingSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  repository_url: string | null;
  repository_provider: RepositoryProvider;
  default_branch: string;
  primary_language: string | null;
  status: ProjectLifecycleStatus;
  health: ProjectHealthStatus;
  quality_score: number | null;
  security_score: number | null;
  open_issues: number;
  last_review_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedProjects {
  items: Project[];
  total: number;
  page: number;
  page_size: number;
}

export interface ProjectCreateInput {
  name: string;
  description?: string;
  repository_url?: string;
  repository_provider: RepositoryProvider;
  default_branch: string;
  primary_language?: string;
}

export interface ReviewFinding {
  id: string;
  file_path: string;
  line_number: number | null;
  end_line: number | null;
  severity: FindingSeverity;
  category: string;
  title: string;
  description: string;
  created_at: string;
}

export interface Review {
  id: string;
  project_id: string;
  project_name: string;
  status: ReviewStatus;
  branch: string;
  quality_score: number | null;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  info_count: number;
  findings_count: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ReviewDetail extends Review {
  findings: ReviewFinding[];
}

export interface PaginatedReviews {
  items: Review[];
  total: number;
  page: number;
  page_size: number;
}

export interface QualityTrendPoint {
  date: string;
  score: number;
}

export interface ReviewActivityPoint {
  date: string;
  reviews: number;
}

export interface IssueDistributionItem {
  name: string;
  value: number;
  color: string;
}

export interface ActivityItem {
  id: string;
  title: string;
  description: string;
  timestamp: string;
  type: "review" | "project" | "finding";
}

export interface DashboardSummary {
  total_projects: number;
  total_reviews: number;
  critical_issues: number;
  average_quality_score: number | null;
  recent_projects: Project[];
  quality_trend: QualityTrendPoint[];
  issue_distribution: IssueDistributionItem[];
  review_activity: ReviewActivityPoint[];
  recent_reviews: Review[];
  activity: ActivityItem[];
}
