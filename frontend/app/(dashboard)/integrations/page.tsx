"use client";

import { Suspense } from "react";

import { AzureDevOpsIntegrationPanel } from "@/components/azure-devops/azure-integration-panel";
import { GitHubIntegrationPanel } from "@/components/github/github-integration-panel";
import { Skeleton } from "@/components/ui/skeleton";
import { typography } from "@/lib/constants/design-tokens";

export default function IntegrationsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Integrations</h1>
        <p className="mt-1 text-sm text-muted">
          Connect source providers to create projects and start reviews.
        </p>
      </div>

      <Suspense fallback={<Skeleton className="h-48 w-full" />}>
        <GitHubIntegrationPanel />
      </Suspense>

      <Suspense fallback={<Skeleton className="h-48 w-full" />}>
        <AzureDevOpsIntegrationPanel />
      </Suspense>
    </div>
  );
}
