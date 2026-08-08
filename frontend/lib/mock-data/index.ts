import { chartPalette } from "@/lib/constants/design-tokens";
import type {
  ActivityItem,
  DashboardMetric,
  FindingSummary,
  IssueDistributionItem,
  LanguageDistributionItem,
  ProjectSummary,
  QualityTrendPoint,
  ReviewActivityPoint,
  ReviewSummary,
} from "@/lib/mock-data/types";

/**
 * Phase 2 mock data only.
 * Replace these exports with API-backed services in later phases.
 * Do not import mock arrays directly inside presentational components —
 * consume through this module.
 */

export const mockDashboardMetrics: DashboardMetric[] = [
  {
    id: "projects",
    title: "Projects",
    value: "24",
    description: "Active workspaces",
    trend: "+12% this month",
    trendDirection: "up",
    status: "default",
    icon: "projects",
  },
  {
    id: "reviews",
    title: "Reviews",
    value: "183",
    description: "Completed analyses",
    trend: "+18 this week",
    trendDirection: "up",
    status: "success",
    icon: "reviews",
  },
  {
    id: "critical",
    title: "Critical Issues",
    value: "7",
    description: "Across all projects",
    trend: "-3 from last week",
    trendDirection: "down",
    status: "danger",
    icon: "critical",
  },
  {
    id: "quality",
    title: "Quality Score",
    value: "9.2",
    description: "Platform average",
    trend: "+0.4",
    trendDirection: "up",
    status: "success",
    icon: "quality",
  },
];

export const mockProjects: ProjectSummary[] = [
  {
    id: "proj-1",
    name: "CodeGuardian API",
    repository: "github.com/example/codeguardian-api",
    language: "C#",
    qualityScore: 9.2,
    securityScore: 94,
    lastReviewAt: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
    openIssues: 12,
    status: "healthy",
  },
  {
    id: "proj-2",
    name: "Payment Gateway",
    repository: "github.com/example/payment-gateway",
    language: "TypeScript",
    qualityScore: 7.4,
    securityScore: 81,
    lastReviewAt: new Date(Date.now() - 8 * 60 * 60 * 1000).toISOString(),
    openIssues: 28,
    status: "at_risk",
  },
  {
    id: "proj-3",
    name: "Inventory Service",
    repository: "github.com/example/inventory-service",
    language: "Python",
    qualityScore: 8.6,
    securityScore: 90,
    lastReviewAt: new Date(Date.now() - 26 * 60 * 60 * 1000).toISOString(),
    openIssues: 9,
    status: "healthy",
  },
  {
    id: "proj-4",
    name: "Legacy Billing",
    repository: "github.com/example/legacy-billing",
    language: "Java",
    qualityScore: 5.1,
    securityScore: 62,
    lastReviewAt: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
    openIssues: 47,
    status: "critical",
  },
];

export const mockReviews: ReviewSummary[] = [
  {
    id: "rev-1",
    projectName: "CodeGuardian API",
    branch: "main",
    status: "completed",
    qualityScore: 9.2,
    findingsCount: 14,
    criticalCount: 1,
    createdAt: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: "rev-2",
    projectName: "Payment Gateway",
    branch: "feature/fraud-checks",
    status: "running",
    qualityScore: null,
    findingsCount: 0,
    criticalCount: 0,
    createdAt: new Date(Date.now() - 25 * 60 * 1000).toISOString(),
  },
  {
    id: "rev-3",
    projectName: "Inventory Service",
    branch: "release/2.4",
    status: "completed",
    qualityScore: 8.6,
    findingsCount: 9,
    criticalCount: 0,
    createdAt: new Date(Date.now() - 26 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: "rev-4",
    projectName: "Legacy Billing",
    branch: "hotfix/auth",
    status: "failed",
    qualityScore: null,
    findingsCount: 0,
    criticalCount: 0,
    createdAt: new Date(Date.now() - 5 * 60 * 60 * 1000).toISOString(),
  },
];

export const mockFindings: FindingSummary[] = [
  {
    id: "find-1",
    title: "SQL injection via unsanitized query parameter",
    file: "src/api/OrdersController.cs",
    line: 142,
    severity: "CRITICAL",
    category: "Security",
    description: "User input is concatenated into a raw SQL query.",
  },
  {
    id: "find-2",
    title: "N+1 database query in order listing",
    file: "src/services/OrderService.ts",
    line: 88,
    severity: "HIGH",
    category: "Performance",
    description: "Each order triggers an additional round-trip for line items.",
  },
  {
    id: "find-3",
    title: "Missing null check before dereference",
    file: "backend/app/services/review.py",
    line: 54,
    severity: "MEDIUM",
    category: "Bug",
    description: "Optional repository metadata may be None at runtime.",
  },
  {
    id: "find-4",
    title: "Public method exceeds complexity threshold",
    file: "services/BillingEngine.java",
    line: 210,
    severity: "LOW",
    category: "Quality",
    description: "Cyclomatic complexity is 18; recommend decomposition.",
  },
  {
    id: "find-5",
    title: "Undocumented public API surface",
    file: "packages/sdk/index.ts",
    line: 12,
    severity: "INFO",
    category: "Documentation",
    description: "Exported helpers lack JSDoc for consumer guidance.",
  },
];

export const mockActivity: ActivityItem[] = [
  {
    id: "act-1",
    title: "Review completed",
    description: "CodeGuardian API · main scored 9.2",
    timestamp: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
    type: "review",
  },
  {
    id: "act-2",
    title: "Critical finding opened",
    description: "SQL injection detected in OrdersController.cs",
    timestamp: new Date(Date.now() - 3 * 60 * 60 * 1000).toISOString(),
    type: "finding",
  },
  {
    id: "act-3",
    title: "Project connected",
    description: "Payment Gateway linked from GitHub",
    timestamp: new Date(Date.now() - 12 * 60 * 60 * 1000).toISOString(),
    type: "project",
  },
  {
    id: "act-4",
    title: "Report generated",
    description: "Inventory Service weekly quality report",
    timestamp: new Date(Date.now() - 30 * 60 * 60 * 1000).toISOString(),
    type: "report",
  },
];

export const mockQualityTrend: QualityTrendPoint[] = [
  { date: "Mon", score: 8.4 },
  { date: "Tue", score: 8.6 },
  { date: "Wed", score: 8.5 },
  { date: "Thu", score: 8.9 },
  { date: "Fri", score: 9.0 },
  { date: "Sat", score: 9.1 },
  { date: "Sun", score: 9.2 },
];

export const mockReviewActivity: ReviewActivityPoint[] = [
  { date: "Mon", reviews: 18 },
  { date: "Tue", reviews: 22 },
  { date: "Wed", reviews: 15 },
  { date: "Thu", reviews: 27 },
  { date: "Fri", reviews: 31 },
  { date: "Sat", reviews: 12 },
  { date: "Sun", reviews: 9 },
];

export const mockIssueDistribution: IssueDistributionItem[] = [
  { name: "Security", value: 18, color: chartPalette.danger },
  { name: "Bugs", value: 24, color: chartPalette.warning },
  { name: "Performance", value: 14, color: chartPalette.primary },
  { name: "Architecture", value: 9, color: chartPalette.quaternary },
  { name: "Quality", value: 31, color: chartPalette.success },
];

export const mockLanguageDistribution: LanguageDistributionItem[] = [
  { name: "TypeScript", value: 34, color: chartPalette.primary },
  { name: "Python", value: 22, color: chartPalette.success },
  { name: "C#", value: 18, color: chartPalette.secondary },
  { name: "Java", value: 16, color: chartPalette.warning },
  { name: "JavaScript", value: 10, color: chartPalette.tertiary },
];

export const mockCodeSample = `def calculate_quality_score(findings):
    weights = {"CRITICAL": 10, "HIGH": 5, "MEDIUM": 2, "LOW": 1, "INFO": 0}
    penalty = sum(weights[f.severity] for f in findings)
    return max(0.0, 10.0 - penalty * 0.1)
`;
