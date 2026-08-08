import assert from "node:assert/strict";
import test from "node:test";

import type {
  AnalyticsFilters,
  ProjectComparisonItem,
  ReportSummary,
  ReportsOverview,
} from "../types/analytics.ts";

test("analytics filters support ranges and project scope", () => {
  const filters: AnalyticsFilters = {
    range: "30d",
    projectId: null,
    start: null,
    end: null,
  };
  assert.equal(filters.range, "30d");
});

test("report summary empty state uses has_data flag", () => {
  const summary: ReportSummary = {
    overall_quality_score: null,
    reviews_completed: 0,
    reviews_failed: 0,
    reviews_started: 0,
    critical_findings: 0,
    high_findings: 0,
    medium_findings: 0,
    low_findings: 0,
    info_findings: 0,
    security_score: null,
    average_review_duration_seconds: null,
    projects_count: 0,
    has_data: false,
    start_date: "2026-07-01",
    end_date: "2026-08-01",
    project_id: null,
  };
  assert.equal(summary.has_data, false);
  assert.equal(summary.overall_quality_score, null);
});

test("project comparison row shape", () => {
  const row: ProjectComparisonItem = {
    project_id: "p1",
    project_name: "Payments",
    quality_score: 8.2,
    security_score: 7.1,
    reviews_count: 3,
    critical_count: 1,
    high_count: 2,
    last_review_at: new Date().toISOString(),
    health: "warning",
  };
  assert.equal(row.health, "warning");
});

test("overview contains chart datasets", () => {
  const overview = {
    summary: {
      has_data: true,
      overall_quality_score: 8,
      reviews_completed: 2,
      reviews_failed: 0,
      reviews_started: 2,
      critical_findings: 1,
      high_findings: 1,
      medium_findings: 0,
      low_findings: 0,
      info_findings: 0,
      security_score: 7,
      average_review_duration_seconds: 120,
      projects_count: 1,
      start_date: "2026-07-01",
      end_date: "2026-08-01",
      project_id: null,
    },
    quality_trend: [{ date: "2026-08-01", score: 8 }],
    review_activity: [{ date: "2026-08-01", started: 1, completed: 1, failed: 0 }],
    finding_trend: [
      { date: "2026-08-01", critical: 1, high: 0, medium: 0, low: 0, info: 0 },
    ],
    severity_distribution: [{ name: "CRITICAL", value: 1, color: "#EF4444" }],
    category_distribution: [{ name: "Security", value: 1, color: "#EF4444" }],
    score_breakdown: {
      overall: 8,
      security: 7,
      reliability: 8,
      performance: 8,
      architecture: 8,
      maintainability: 8,
      testing: 7,
    },
    security: {
      security_score: 7,
      critical_security_findings: 1,
      high_security_findings: 0,
      security_findings_total: 1,
      trend: [],
    },
    source_contribution: {
      static_analyzer: 1,
      ai_agent: 0,
      ai_unavailable_reviews: 1,
    },
    project_comparison: [],
    health_trend: [],
    recent_reviews: [],
  } satisfies ReportsOverview;

  assert.equal(overview.quality_trend.length, 1);
  assert.equal(overview.source_contribution.ai_unavailable_reviews, 1);
});

test("export datasets are constrained", () => {
  const datasets = ["project_summary", "review_summary", "finding_summary"];
  assert.ok(datasets.includes("project_summary"));
});
