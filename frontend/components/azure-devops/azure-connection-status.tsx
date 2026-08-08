"use client";

import { Cloud } from "lucide-react";

import { StatusBadge } from "@/components/ui/status-badge";
import type { AzureDevOpsConnection } from "@/types/azure-devops";

interface AzureDevOpsConnectionStatusProps {
  connection: AzureDevOpsConnection | null;
  loading?: boolean;
}

export function AzureDevOpsConnectionStatus({
  connection,
  loading = false,
}: AzureDevOpsConnectionStatusProps) {
  if (loading) {
    return <p className="text-sm text-muted">Checking Azure DevOps connection…</p>;
  }
  if (!connection?.connected) {
    return (
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Cloud className="size-4 text-muted" />
        <span className="text-muted">Azure DevOps</span>
        <StatusBadge label="Not connected" tone="muted" />
      </div>
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <Cloud className="size-4" />
      <span>Connected</span>
      {connection.organization ? (
        <span className="font-medium text-text">
          Organization: {connection.organization}
        </span>
      ) : (
        <span className="font-medium text-text">{connection.display_name}</span>
      )}
      <StatusBadge label="Connected" tone="success" />
    </div>
  );
}
