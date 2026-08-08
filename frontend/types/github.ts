export interface GitHubConnection {
  connected: boolean;
  configured: boolean;
  github_username: string | null;
  github_user_id: string | null;
  github_avatar_url: string | null;
  scopes: string | null;
  connected_at: string | null;
  last_used_at: string | null;
}

export interface GitHubAuthorizeResponse {
  authorize_url: string;
}

export interface GitHubRepository {
  id: string;
  full_name: string;
  name: string;
  owner: string;
  private: boolean;
  html_url: string;
  description: string | null;
  default_branch: string;
  language: string | null;
  updated_at: string | null;
  visibility: string;
}

export interface GitHubRepositoryList {
  items: GitHubRepository[];
  page: number;
  per_page: number;
  has_more: boolean;
}

export interface GitHubBranch {
  name: string;
  commit_sha: string;
  protected: boolean;
}

export interface GitHubBranchList {
  items: GitHubBranch[];
  page: number;
  per_page: number;
  has_more: boolean;
}

export interface GitHubProjectConfig {
  name: string;
  description?: string;
  owner: string;
  repo: string;
  default_branch?: string;
  primary_language?: string;
}
