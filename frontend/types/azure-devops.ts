export interface AzureDevOpsConnection {
  connected: boolean;
  configured: boolean;
  display_name: string | null;
  email: string | null;
  organization: string | null;
  organization_id: string | null;
  scopes: string | null;
  connected_at: string | null;
  last_used_at: string | null;
}

export interface AzureDevOpsAuthorizeResponse {
  authorize_url: string;
}

export interface AzureOrganization {
  account_id: string;
  account_name: string;
  account_uri: string | null;
}

export interface AzureProject {
  id: string;
  name: string;
  description: string | null;
  visibility: string | null;
  last_update_time: string | null;
  url: string | null;
}

export interface AzureRepository {
  id: string;
  name: string;
  url: string | null;
  web_url: string | null;
  default_branch: string;
  project_id: string;
  project_name: string;
  size: number | null;
}

export interface AzureBranch {
  name: string;
  commit_sha: string;
  is_default: boolean;
}

export interface AzureProjectConfig {
  name: string;
  description?: string;
  organization: string;
  azure_project: string;
  repository_id: string;
  default_branch?: string;
  primary_language?: string;
}
