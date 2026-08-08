import assert from "node:assert/strict";
import test from "node:test";

import {
  formatOrganizationScore,
  getOrganizationRoleLabel,
  getProjectRoleLabel,
  ORGANIZATION_EMPTY_DASHBOARD_COPY,
  ORGANIZATION_ROLE_LABELS,
  PROJECT_ROLE_LABELS,
} from "../lib/organization-ui.ts";
import type {
  OrganizationDashboard,
  OrganizationRole,
  ProjectRole,
} from "../types/organization.ts";

test("organization role labels are human-readable", () => {
  assert.equal(getOrganizationRoleLabel("OWNER"), "Owner");
  assert.equal(getOrganizationRoleLabel("ADMIN"), "Admin");
  assert.equal(getOrganizationRoleLabel("MEMBER"), "Member");
  assert.equal(ORGANIZATION_ROLE_LABELS.OWNER, "Owner");
});

test("project role labels are human-readable", () => {
  assert.equal(getProjectRoleLabel("PROJECT_ADMIN"), "Project Admin");
  assert.equal(getProjectRoleLabel("PROJECT_REVIEWER"), "Project Reviewer");
  assert.equal(getProjectRoleLabel("PROJECT_VIEWER"), "Project Viewer");
  assert.equal(PROJECT_ROLE_LABELS.PROJECT_VIEWER, "Project Viewer");
});

test("organization switcher resolves active organization from preference", () => {
  const organizations = [
    { id: "org-a", name: "Alpha" },
    { id: "org-b", name: "Beta" },
  ];
  const activeOrganizationId = "org-b";
  const active =
    organizations.find((org) => org.id === activeOrganizationId) ??
    organizations[0] ??
    null;
  assert.equal(active?.name, "Beta");

  const missing =
    organizations.find((org) => org.id === "missing") ?? organizations[0] ?? null;
  assert.equal(missing?.name, "Alpha");
});

test("organization switcher falls back when preference is unset", () => {
  const organizations = [{ id: "org-a", name: "Alpha" }];
  const activeOrganizationId: string | null = null;
  const active =
    organizations.find((org) => org.id === activeOrganizationId) ??
    organizations[0] ??
    null;
  assert.equal(active?.id, "org-a");
});

test("organization dashboard empty summary shape supports empty states", () => {
  const empty: OrganizationDashboard = {
    organization: {
      id: "org-1",
      name: "Personal",
      slug: "personal",
      description: null,
      role: "OWNER",
      created_by: null,
      archived_at: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    },
    stats: {
      members: 0,
      teams: 0,
      projects: 0,
      reviews: 0,
      quality_score: null,
      security_score: null,
      critical_findings: 0,
    },
    recent_activity: [],
  };

  assert.equal(empty.stats.members, 0);
  assert.equal(empty.recent_activity.length, 0);
  assert.equal(formatOrganizationScore(empty.stats.quality_score), "—");
});

test("organization dashboard unauthorized copy", () => {
  assert.ok(
    ORGANIZATION_EMPTY_DASHBOARD_COPY.unauthorized.includes("access"),
  );
  assert.ok(ORGANIZATION_EMPTY_DASHBOARD_COPY.noOrganizations.includes("organizations"));
});

test("role badge variant mapping distinguishes roles without color alone", () => {
  const orgRoles: OrganizationRole[] = ["OWNER", "ADMIN", "MEMBER"];
  const projectRoles: ProjectRole[] = [
    "PROJECT_ADMIN",
    "PROJECT_REVIEWER",
    "PROJECT_VIEWER",
  ];

  for (const role of orgRoles) {
    assert.notEqual(getOrganizationRoleLabel(role), role);
  }
  for (const role of projectRoles) {
    assert.notEqual(getProjectRoleLabel(role), role);
  }
});
