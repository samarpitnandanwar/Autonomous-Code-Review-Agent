import assert from "node:assert/strict";
import test from "node:test";

import type {
  AzureBranch,
  AzureDevOpsConnection,
  AzureProjectConfig,
  AzureRepository,
} from "../types/azure-devops.ts";

function connectionLabel(connection: AzureDevOpsConnection): string {
  if (!connection.connected) return "Not connected";
  if (connection.organization) {
    return `Connected · ${connection.organization}`;
  }
  return `Connected · ${connection.display_name}`;
}

function buildAzureProjectPayload(
  organization: string,
  azureProject: string,
  repo: AzureRepository,
  branch: AzureBranch,
  name: string,
): AzureProjectConfig {
  return {
    name,
    organization,
    azure_project: azureProject,
    repository_id: repo.id,
    default_branch: branch.name,
  };
}

function repositoryPath(
  organization: string,
  project: string,
  repository: string,
): string {
  return `${organization}/${project}/${repository}`;
}

test("azure connection label", () => {
  assert.equal(
    connectionLabel({
      connected: false,
      configured: true,
      display_name: null,
      email: null,
      organization: null,
      organization_id: null,
      scopes: null,
      connected_at: null,
      last_used_at: null,
    }),
    "Not connected",
  );
  assert.equal(
    connectionLabel({
      connected: true,
      configured: true,
      display_name: "Ada",
      email: null,
      organization: "contoso",
      organization_id: "1",
      scopes: null,
      connected_at: null,
      last_used_at: null,
    }),
    "Connected · contoso",
  );
});

test("azure project payload maps org project repo branch", () => {
  const repo: AzureRepository = {
    id: "repo-1",
    name: "api",
    url: null,
    web_url: "https://dev.azure.com/contoso/Web/_git/api",
    default_branch: "main",
    project_id: "p1",
    project_name: "Web",
    size: null,
  };
  const branch: AzureBranch = {
    name: "develop",
    commit_sha: "abc123",
    is_default: false,
  };
  const payload = buildAzureProjectPayload("contoso", "Web", repo, branch, "API");
  assert.equal(payload.organization, "contoso");
  assert.equal(payload.azure_project, "Web");
  assert.equal(payload.repository_id, "repo-1");
  assert.equal(payload.default_branch, "develop");
});

test("repository path formatting", () => {
  assert.equal(
    repositoryPath("contoso", "Web", "api"),
    "contoso/Web/api",
  );
});
