"use client";

import { Suspense } from "react";
import { Plug } from "lucide-react";

import { GitHubIntegrationPanel } from "@/components/github/github-integration-panel";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Plug className="size-5" />
            Azure DevOps
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted">
            Azure DevOps integration is reserved for a later phase.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
