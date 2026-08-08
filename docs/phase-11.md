# Phase 11 — Azure DevOps Integration

## Authentication architecture

Phase 11 uses **Microsoft Entra ID (Azure AD) OAuth 2.0** authorization-code flow
with the Azure DevOps resource scope:

`499b84ac-1321-427f-aa17-267ca6975798/user_impersonation offline_access`

Why Entra ID (not classic VSTS OAuth):
- Current Microsoft-recommended path for Azure DevOps REST access
- Refresh tokens via `offline_access`
- Configurable tenant (`common` or directory ID)

Tokens are encrypted with the shared Phase 10 `token_crypto` Fernet helpers.

## Provider abstraction

```
RepositoryProvider
 ├── UploadRepositoryProvider
 ├── GitHubRepositoryProvider
 └── AzureDevOpsRepositoryProvider
```

Azure downloads feed the **same** review pipeline as GitHub/ZIP.

## Multi-organization design

`azure_devops_connections` stores one OAuth identity per CodeGuardian user.
Organizations are listed dynamically from the Azure DevOps Accounts API, so
multiple orgs are supported without a schema rewrite. The optional
`organization` / `organization_id` columns cache the last-used account.

## Deferred

PR comments, webhooks, pipeline execution, auto-fixes, deployment.
