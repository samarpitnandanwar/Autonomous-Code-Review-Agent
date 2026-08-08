export type FindingSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
export type ProjectStatus = "healthy" | "at_risk" | "critical" | "inactive";
export type ReviewStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export interface DashboardMetric {
  id: string;
  title: string;
  value: string;
  description: string;
  trend: string;
  trendDirection: "up" | "down" | "neutral";
  status?: "success" | "warning" | "danger" | "default";
  icon: "projects" | "reviews" | "critical" | "quality";
}

export interface ProjectSummary {
  id: string;
  name: string;
  repository: string;
  language: string;
  qualityScore: number;
  securityScore: number;
  lastReviewAt: string;
  openIssues: number;
  status: ProjectStatus;
}

export interface ReviewSummary {
  id: string;
  projectName: string;
  branch: string;
  status: ReviewStatus;
  qualityScore: number | null;
  findingsCount: number;
  criticalCount: number;
  createdAt: string;
}

export interface FindingSummary {
  id: string;
  title: string;
  file: string;
  line: number;
  severity: FindingSeverity;
  category: string;
  description: string;
}

export interface ActivityItem {
  id: string;
  title: string;
  description: string;
  timestamp: string;
  type: "review" | "project" | "finding" | "report";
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

export interface LanguageDistributionItem {
  name: string;
  value: number;
  color: string;
}
