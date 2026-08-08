import assert from "node:assert/strict";
import test from "node:test";

import type {
  GitHubBranch,
  GitHubConnection,
  GitHubProjectConfig,
  GitHubRepository,
} from "../types/github.ts";

function connectionLabel(connection: GitHubConnection): string {
  if (!connection.connected) return "Not connected";
  return `Connected as @${connection.github_username}`;
}

function buildProjectPayload(
  repo: GitHubRepository,
  branch: GitHubBranch,
  name: string,
): GitHubProjectConfig {
  return {
    name,
    description: repo.description ?? undefined,
    owner: repo.owner,
    repo: repo.name,
    default_branch: branch.name,
    primary_language: repo.language ?? undefined,
  };
}

function shortSha(sha: string | null | undefined): string {
  if (!sha) return "—";
  return sha.slice(0, 7);
}

function filterRepos(
  items: GitHubRepository[],
  query: string,
): GitHubRepository[] {
  const needle = query.trim().toLowerCase();
  if (!needle) return items;
  return items.filter(
    (item) =>
      item.name.toLowerCase().includes(needle) ||
      item.full_name.toLowerCase().includes(needle),
  );
}

test("connection label reflects connected and disconnected states", () => {
  assert.equal(
    connectionLabel({
      connected: false,
      configured: true,
      github_username: null,
      github_user_id: null,
      github_avatar_url: null,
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
      github_username: "octocat",
      github_user_id: "1",
      github_avatar_url: null,
      scopes: "repo",
      connected_at: "2026-01-01T00:00:00Z",
      last_used_at: null,
    }),
    "Connected as @octocat",
  );
});

test("github project payload maps repository and branch", () => {
  const repo: GitHubRepository = {
    id: "1",
    full_name: "octocat/hello",
    name: "hello",
    owner: "octocat",
    private: false,
    html_url: "https://github.com/octocat/hello",
    description: "Demo",
    default_branch: "main",
    language: "Python",
    updated_at: null,
    visibility: "public",
  };
  const branch: GitHubBranch = {
    name: "develop",
    commit_sha: "abcdef1234567890",
    protected: false,
  };
  const payload = buildProjectPayload(repo, branch, "Hello");
  assert.equal(payload.owner, "octocat");
  assert.equal(payload.repo, "hello");
  assert.equal(payload.default_branch, "develop");
  assert.equal(payload.primary_language, "Python");
});

test("repository search filters by name", () => {
  const items: GitHubRepository[] = [
    {
      id: "1",
      full_name: "a/alpha",
      name: "alpha",
      owner: "a",
      private: false,
      html_url: "https://github.com/a/alpha",
      description: null,
      default_branch: "main",
      language: null,
      updated_at: null,
      visibility: "public",
    },
    {
      id: "2",
      full_name: "b/beta",
      name: "beta",
      owner: "b",
      private: true,
      html_url: "https://github.com/b/beta",
      description: null,
      default_branch: "main",
      language: null,
      updated_at: null,
      visibility: "private",
    },
  ];
  assert.equal(filterRepos(items, "bet").length, 1);
  assert.equal(filterRepos(items, "bet")[0]?.name, "beta");
});

test("short commit sha truncates safely", () => {
  assert.equal(shortSha("deadbeefcafebabe"), "deadbee");
  assert.equal(shortSha(null), "—");
});
