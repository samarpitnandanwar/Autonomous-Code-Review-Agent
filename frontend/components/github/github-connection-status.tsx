"use client";

import { FolderGit2 } from "lucide-react";

import { StatusBadge } from "@/components/ui/status-badge";
import type { GitHubConnection } from "@/types/github";

interface GitHubConnectionStatusProps {
  connection: GitHubConnection | null;
  loading?: boolean;
}

export function GitHubConnectionStatus({
  connection,
  loading = false,
}: GitHubConnectionStatusProps) {
  if (loading) {
    return <p className="text-sm text-muted">Checking GitHub connection…</p>;
  }
  if (!connection?.connected) {
    return (
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <FolderGit2 className="size-4 text-muted" />
        <span className="text-muted">GitHub</span>
        <StatusBadge label="Not connected" tone="muted" />
      </div>
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <FolderGit2 className="size-4" />
      <span>Connected as</span>
      <span className="font-medium text-text">@{connection.github_username}</span>
      <StatusBadge label="Connected" tone="success" />
    </div>
  );
}
