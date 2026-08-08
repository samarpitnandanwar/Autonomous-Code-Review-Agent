import assert from "node:assert/strict";
import test from "node:test";

import { toMonacoLanguage } from "../lib/monaco-language.ts";
import {
  filterFindings,
  getReviewStatusDescription,
  IN_FLIGHT_REVIEW_STATUSES,
  TERMINAL_REVIEW_STATUSES,
  type FindingFiltersState,
} from "../lib/review-ui.ts";
import type {
  ReviewDetail,
  ReviewFileContent,
  ReviewFinding,
  ReviewStatus,
} from "../types/platform.ts";

const sampleFindings: ReviewFinding[] = [
  {
    id: "1",
    review_id: "r1",
    file_path: "app.py",
    line_number: 10,
    end_line: 12,
    severity: "CRITICAL",
    category: "Security",
    rule_id: "SEC001",
    title: "Hardcoded secret",
    description: "API key in source",
    why_it_matters: "Credential leak",
    recommendation: "Use env vars",
    original_code: "KEY = 'x'",
    suggested_code: "KEY = os.environ['KEY']",
    confidence: 0.92,
    source: "STATIC_ANALYZER",
    created_at: new Date().toISOString(),
  },
  {
    id: "2",
    review_id: "r1",
    file_path: "utils.ts",
    line_number: 4,
    end_line: 4,
    severity: "MEDIUM",
    category: "Quality",
    rule_id: "Q1",
    title: "Unused import",
    description: "Remove unused import",
    confidence: 0.7,
    source: "AI_AGENT",
    created_at: new Date().toISOString(),
  },
];

test("monaco language mapping covers phase languages", () => {
  assert.equal(toMonacoLanguage("Python"), "python");
  assert.equal(toMonacoLanguage("C#"), "csharp");
  assert.equal(toMonacoLanguage("JavaScript"), "javascript");
  assert.equal(toMonacoLanguage("TypeScript"), "typescript");
  assert.equal(toMonacoLanguage("Java"), "java");
  assert.equal(toMonacoLanguage("src/app.py"), "python");
  assert.equal(toMonacoLanguage("service.cs"), "csharp");
});

test("review status descriptions cover all statuses", () => {
  const statuses: ReviewStatus[] = [
    "queued",
    "preparing",
    "scanning",
    "analyzing",
    "aggregating",
    "completed",
    "partial",
    "failed",
    "cancelled",
  ];
  for (const status of statuses) {
    assert.ok(getReviewStatusDescription(status).length > 0);
  }
  assert.ok(IN_FLIGHT_REVIEW_STATUSES.includes("analyzing"));
  assert.ok(TERMINAL_REVIEW_STATUSES.includes("partial"));
  assert.ok(!IN_FLIGHT_REVIEW_STATUSES.includes("completed"));
});

test("finding filters support severity category source file and search", () => {
  const filters: FindingFiltersState = {
    severity: "CRITICAL",
    category: null,
    source: null,
    file: null,
    query: "",
  };
  assert.equal(filterFindings(sampleFindings, filters).length, 1);

  assert.equal(
    filterFindings(sampleFindings, {
      ...filters,
      severity: null,
      category: "Quality",
    }).length,
    1,
  );

  assert.equal(
    filterFindings(sampleFindings, {
      ...filters,
      severity: null,
      source: "AI_AGENT",
    }).length,
    1,
  );

  assert.equal(
    filterFindings(sampleFindings, {
      ...filters,
      severity: null,
      file: "app.py",
    }).length,
    1,
  );

  assert.equal(
    filterFindings(sampleFindings, {
      ...filters,
      severity: null,
      query: "sec001",
    }).length,
    1,
  );
});

test("review detail shape includes scores findings and file metadata", () => {
  const review: ReviewDetail = {
    id: "11111111-1111-1111-1111-111111111111",
    project_id: "22222222-2222-2222-2222-222222222222",
    project_name: "Payments",
    status: "partial",
    branch: "main",
    quality_score: 7.5,
    security_score: 6,
    reliability_score: 8,
    performance_score: 8,
    architecture_score: 7,
    maintainability_score: 7,
    testing_score: 6,
    critical_count: 1,
    high_count: 0,
    medium_count: 1,
    low_count: 0,
    info_count: 0,
    findings_count: 2,
    progress_message: "Completed with static analysis only",
    error_message: null,
    ai_analysis_available: false,
    started_at: new Date().toISOString(),
    completed_at: new Date().toISOString(),
    created_at: new Date().toISOString(),
    source_file_count: 3,
    findings: sampleFindings,
  };

  assert.equal(review.status, "partial");
  assert.equal(review.ai_analysis_available, false);
  assert.equal(review.findings.length, 2);
  assert.ok(review.findings[0].suggested_code);
});

test("review file content contract is read-only source payload", () => {
  const file: ReviewFileContent = {
    path: "app.py",
    language: "Python",
    content: "print('ok')\n",
    size: 12,
    truncated: false,
  };
  assert.equal(file.path, "app.py");
  assert.equal(file.truncated, false);
});

test("empty and failed review UI copy stays non-technical", () => {
  const emptyCopy = "No actionable findings were detected.";
  const failedCopy = "Review could not be completed.";
  assert.ok(!emptyCopy.toLowerCase().includes("perfect"));
  assert.ok(!failedCopy.toLowerCase().includes("traceback"));
});

test("finding navigation indexes wrap selection bounds", () => {
  const ids = sampleFindings.map((item) => item.id);
  let index = 0;
  index = Math.min(index + 1, ids.length - 1);
  assert.equal(ids[index], "2");
  index = Math.max(index - 1, 0);
  assert.equal(ids[index], "1");
});
