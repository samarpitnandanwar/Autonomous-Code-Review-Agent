"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Cloud, Unplug } from "lucide-react";

import { AzureDevOpsConnectButton } from "@/components/azure-devops/azure-connect-button";
import { AzureDevOpsConnectionStatus } from "@/components/azure-devops/azure-connection-status";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { azureDevOpsService } from "@/services/azure-devops";
import type { AzureDevOpsConnection } from "@/types/azure-devops";

export function AzureDevOpsIntegrationPanel() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { isAuthenticated, isInitialized } = useAuth();
  const [connection, setConnection] = useState<AzureDevOpsConnection | null>(null);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await azureDevOpsService.getConnection();
      setConnection(data);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load Azure DevOps connection.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, load]);

  useEffect(() => {
    const status = searchParams.get("azure");
    if (!status) return;
    if (status === "connected") {
      toast.success(
        `Azure DevOps connected${searchParams.get("name") ? ` as ${searchParams.get("name")}` : ""}.`,
      );
    } else if (status === "denied") {
      toast.error("Azure DevOps authorization was denied.");
    } else if (status === "invalid_state") {
      toast.error("Azure DevOps authorization state was invalid. Please try again.");
    } else if (status === "error") {
      toast.error("Azure DevOps authorization failed. Please try again.");
    }
    router.replace("/integrations");
  }, [searchParams, router]);

  async function onConnect() {
    setConnecting(true);
    try {
      const { authorize_url } = await azureDevOpsService.connect();
      window.location.assign(authorize_url);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to start Azure DevOps authorization.",
      );
      setConnecting(false);
    }
  }

  async function onDisconnect() {
    setDisconnecting(true);
    try {
      const next = await azureDevOpsService.disconnect();
      setConnection(next);
      toast.success("Azure DevOps disconnected. Existing reviews were kept.");
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to disconnect Azure DevOps.",
      );
    } finally {
      setDisconnecting(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between gap-4">
        <div className="space-y-1">
          <CardTitle className="flex items-center gap-2">
            <Cloud className="size-5" />
            Azure DevOps
          </CardTitle>
          <p className="text-sm text-muted">
            Connect Azure DevOps to browse organizations, projects, and Git
            repositories.
          </p>
        </div>
        <AzureDevOpsConnectionStatus connection={connection} loading={loading} />
      </CardHeader>
      <CardContent className="space-y-4">
        {error ? (
          <ErrorState
            title="Azure DevOps unavailable"
            message={error}
            onRetry={() => void load()}
          />
        ) : null}

        {loading ? <Skeleton className="h-16 w-full" /> : null}

        {!loading && connection && !connection.configured ? (
          <p className="rounded-lg border border-border bg-surface px-4 py-3 text-sm text-muted">
            Azure DevOps OAuth is not configured on the server yet. Set{" "}
            <span className="font-mono text-text">AZURE_DEVOPS_CLIENT_ID</span>{" "}
            and{" "}
            <span className="font-mono text-text">AZURE_DEVOPS_CLIENT_SECRET</span>.
          </p>
        ) : null}

        {!loading && connection?.connected ? (
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="text-sm text-muted">
              <p className={typography.label}>Account</p>
              <p className="mt-1 text-text">{connection.display_name}</p>
              {connection.organization ? (
                <p className="mt-1 text-text">
                  Organization: {connection.organization}
                </p>
              ) : null}
              <p className="mt-2 text-xs">
                Access tokens stay encrypted on the server and are never shown
                here. Multiple organizations remain available through the API.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              onClick={() => void onDisconnect()}
              disabled={disconnecting}
            >
              <Unplug className="size-4" />
              {disconnecting ? "Disconnecting…" : "Disconnect"}
            </Button>
          </div>
        ) : null}

        {!loading && connection && !connection.connected ? (
          <div className="flex flex-wrap items-center gap-3">
            <AzureDevOpsConnectButton
              onClick={() => void onConnect()}
              loading={connecting}
              disabled={!connection.configured}
            />
            <p className="text-xs text-muted">
              CodeGuardian requests Azure DevOps code read access via Microsoft
              Entra ID. No passwords are collected.
            </p>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
