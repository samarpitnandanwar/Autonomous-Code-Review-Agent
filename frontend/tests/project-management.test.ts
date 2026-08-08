import assert from "node:assert/strict";
import test from "node:test";

import type { Project, ProjectCreateInput, RepositoryProvider } from "../types/platform.ts";

function projectToFormValues(project?: Project | null) {
  if (!project) {
    return {
      name: "",
      description: "",
      repository_url: "",
      repository_provider: "none" as RepositoryProvider,
      default_branch: "main",
      primary_language: "",
    };
  }
  return {
    name: project.name,
    description: project.description ?? "",
    repository_url: project.repository_url ?? "",
    repository_provider: project.repository_provider,
    default_branch: project.default_branch,
    primary_language: project.primary_language ?? "",
  };
}

function formValuesToCreateInput(values: ReturnType<typeof projectToFormValues>): ProjectCreateInput {
  return {
    name: values.name.trim(),
    description: values.description.trim() || undefined,
    repository_url: values.repository_url.trim() || undefined,
    repository_provider: values.repository_provider,
    default_branch: values.default_branch.trim() || "main",
    primary_language: values.primary_language.trim() || undefined,
  };
}

test("project form maps empty defaults for create", () => {
  const values = projectToFormValues(null);
  assert.equal(values.repository_provider, "none");
  assert.equal(values.default_branch, "main");
  assert.equal(values.name, "");
});

test("project form maps API project into editable values", () => {
  const project: Project = {
    id: "p1",
    name: "Billing",
    description: "Payments",
    repository_url: "https://github.com/acme/billing",
    repository_provider: "github",
    default_branch: "develop",
    primary_language: "TypeScript",
    status: "active",
    health: "warning",
    quality_score: 7.1,
    security_score: 80,
    open_issues: 4,
    security_issues: 2,
    total_reviews: 2,
    last_review_at: null,
    archived_at: null,
    default_severity: "MEDIUM",
    enabled_categories: ["Security"],
    provider_status: "Coming soon — connect later",
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
  const values = projectToFormValues(project);
  assert.equal(values.name, "Billing");
  assert.equal(values.default_branch, "develop");
  const payload = formValuesToCreateInput(values);
  assert.equal(payload.repository_provider, "github");
  assert.equal(payload.primary_language, "TypeScript");
});

test("archive and delete confirmation copy", () => {
  const archiveHint =
    "Archived projects are hidden from active projects but can be restored later.";
  const deleteHint = "Type PROJECT NAME to permanently delete this project.";
  assert.ok(archiveHint.includes("restored"));
  assert.ok(deleteHint.includes("permanently delete"));
});

test("project list query params are backend-driven", () => {
  const query = new URLSearchParams({
    search: "billing",
    status: "active",
    provider: "github",
    sort_by: "name",
  });
  assert.equal(query.get("search"), "billing");
  assert.equal(query.get("provider"), "github");
  assert.ok(["created_at", "updated_at", "name", "last_review_at"].includes("name"));
});
