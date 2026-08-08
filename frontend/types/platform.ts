export type RepositoryProvider =
  | "none"
  | "github"
  | "azure_devops"
  | "upload";
export type ProjectLifecycleStatus = "active" | "archived";
export type ProjectHealthStatus =
  | "healthy"
  | "warning"
  | "critical"
  | "no_data";
export type ReviewStatus =
  | "queued"
  | "preparing"
  | "scanning"
  | "analyzing"
  | "aggregating"
  | "completed"
  | "partial"
  | "failed"
  | "cancelled";
export type FindingSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
export type FindingSource = "STATIC_ANALYZER" | "AI_AGENT";
export type ProjectActivityAction =
  | "CREATE"
  | "UPDATE"
  | "ARCHIVE"
  | "RESTORE"
  | "DELETE"
  | "REVIEW_STARTED"
  | "REVIEW_COMPLETED"
  | "REVIEW_FAILED"
  | "REVIEW_CANCELLED"
  | "GITHUB_CONNECTED"
  | "GITHUB_DISCONNECTED"
  | "GITHUB_REPOSITORY_ATTACHED"
  | "GITHUB_REVIEW_STARTED"
  | "AZURE_DEVOPS_CONNECTED"
  | "AZURE_DEVOPS_DISCONNECTED"
  | "AZURE_DEVOPS_REPOSITORY_ATTACHED"
  | "AZURE_DEVOPS_REVIEW_STARTED";

export const REVIEW_CATEGORIES = [
  "Bug",
  "Security",
  "Performance",
  "Architecture",
  "Quality",
  "Documentation",
  "Testing",
] as const;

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
  security_issues: number;
  total_reviews: number;
  last_review_at: string | null;
  archived_at: string | null;
  default_severity: FindingSeverity;
  enabled_categories: string[];
  provider_status: string;
  github_owner?: string | null;
  github_repo?: string | null;
  github_repo_id?: string | null;
  last_analyzed_commit?: string | null;
  azure_organization?: string | null;
  azure_project?: string | null;
  azure_project_id?: string | null;
  azure_repository_id?: string | null;
  azure_repository_name?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedProjects {
  items: Project[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProjectCreateInput {
  name: string;
  description?: string;
  repository_url?: string;
  repository_provider: RepositoryProvider;
  default_branch: string;
  primary_language?: string;
  default_severity?: FindingSeverity;
  enabled_categories?: string[];
}

export interface ProjectUpdateInput {
  name?: string;
  description?: string | null;
  repository_url?: string | null;
  repository_provider?: RepositoryProvider;
  default_branch?: string;
  primary_language?: string | null;
  default_severity?: FindingSeverity;
  enabled_categories?: string[];
}

export interface ReviewFinding {
  id: string;
  review_id?: string;
  file_path: string;
  line_number: number | null;
  end_line: number | null;
  severity: FindingSeverity;
  category: string;
  rule_id?: string | null;
  title: string;
  description: string;
  why_it_matters?: string | null;
  recommendation?: string | null;
  original_code?: string | null;
  suggested_code?: string | null;
  confidence?: number | null;
  source?: FindingSource;
  created_at: string;
}

export interface Review {
  id: string;
  project_id: string;
  project_name: string;
  status: ReviewStatus;
  branch: string;
  commit_sha?: string | null;
  source_provider?: string | null;
  repository_full_name?: string | null;
  quality_score: number | null;
  security_score?: number | null;
  reliability_score?: number | null;
  performance_score?: number | null;
  architecture_score?: number | null;
  maintainability_score?: number | null;
  testing_score?: number | null;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  info_count: number;
  findings_count: number;
  progress_message?: string | null;
  error_message?: string | null;
  language_summary?: Record<string, unknown> | null;
  ai_analysis_available?: boolean;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ReviewDetail extends Review {
  findings: ReviewFinding[];
  source_file_count?: number;
}

export interface ReviewFileMeta {
  path: string;
  language: string | null;
  size: number | null;
  line_count: number | null;
}

export interface ReviewFileList {
  review_id: string;
  files: ReviewFileMeta[];
}

export interface ReviewFileContent {
  path: string;
  language: string | null;
  content: string;
  size: number;
  truncated: boolean;
}

export interface PaginatedReviews {
  items: Review[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaginatedFindings {
  items: ReviewFinding[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProjectActivity {
  id: string;
  project_id: string;
  actor_id: string | null;
  action: ProjectActivityAction;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface PaginatedActivity {
  items: ProjectActivity[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface StartReviewInput {
  branch?: string;
  categories?: string[];
  with_sample_findings?: boolean;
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
