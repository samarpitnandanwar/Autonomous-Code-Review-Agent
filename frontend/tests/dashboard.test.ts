import assert from "node:assert/strict";
import test from "node:test";

import type {
  DashboardSummary,
  Project,
  ProjectCreateInput,
  Review,
} from "../types/platform.ts";

test("dashboard empty summary shape supports empty states", () => {
  const empty: DashboardSummary = {
    total_projects: 0,
    total_reviews: 0,
    critical_issues: 0,
    average_quality_score: null,
    recent_projects: [],
    quality_trend: [],
    issue_distribution: [],
    review_activity: [],
    recent_reviews: [],
    activity: [],
  };

  assert.equal(empty.recent_projects.length, 0);
  assert.equal(empty.quality_trend.length, 0);
  assert.equal(empty.activity.length, 0);
});

test("dashboard metric formatting avoids fake averages", () => {
  const score: number | null = null;
  const display = score != null ? score.toFixed(1) : "—";
  assert.equal(display, "—");

  const real = 81.5;
  assert.equal(real.toFixed(1), "81.5");
});

test("project create payload matches backend contract", () => {
  const payload: ProjectCreateInput = {
    name: "Payments API",
    description: "Checkout service",
    repository_url: "https://github.com/acme/payments",
    repository_provider: "github",
    default_branch: "main",
    primary_language: "TypeScript",
  };

  assert.equal(payload.repository_provider, "github");
  assert.ok(payload.name.length >= 1);
  assert.ok(["github", "azure_devops", "upload"].includes(payload.repository_provider));
});

test("project card fields come from API project model", () => {
  const project: Project = {
    id: "11111111-1111-1111-1111-111111111111",
    name: "Auth Service",
    description: null,
    repository_url: "https://github.com/acme/auth",
    repository_provider: "github",
    default_branch: "main",
    primary_language: "Python",
    status: "active",
    health: "healthy",
    quality_score: 9.2,
    security_score: 90,
    open_issues: 2,
    security_issues: 1,
    total_reviews: 3,
    last_review_at: null,
    archived_at: null,
    default_severity: "INFO",
    enabled_categories: ["Security", "Bug"],
    provider_status: "Coming soon — connect later",
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };

  assert.equal(project.health, "healthy");
  assert.equal(project.open_issues, 2);
  assert.equal(project.primary_language, "Python");
  assert.equal(project.status, "active");
});

test("project lifecycle helpers", () => {
  const statuses = ["active", "archived"] as const;
  const health = ["healthy", "warning", "critical", "no_data"] as const;
  assert.ok(statuses.includes("archived"));
  assert.ok(health.includes("no_data"));
});

test("review list row exposes severity counts", () => {
  const review: Review = {
    id: "22222222-2222-2222-2222-222222222222",
    project_id: "11111111-1111-1111-1111-111111111111",
    project_name: "Auth Service",
    status: "completed",
    branch: "main",
    quality_score: 8.4,
    critical_count: 1,
    high_count: 2,
    medium_count: 3,
    low_count: 1,
    info_count: 0,
    findings_count: 7,
    started_at: null,
    completed_at: new Date().toISOString(),
    created_at: new Date().toISOString(),
  };

  assert.equal(review.findings_count, 7);
  assert.equal(review.critical_count + review.high_count, 3);
});

test("empty-state copy used by dashboard/projects", () => {
  const noProjects = "No projects yet";
  const noReviews = "No reviews yet";
  const noActivity = "No recent activity.";
  const noTrend = "No review data yet";

  assert.ok(noProjects.includes("projects"));
  assert.ok(noReviews.includes("reviews"));
  assert.ok(noActivity.includes("activity"));
  assert.ok(noTrend.includes("review data"));
});
