"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { AuditLogTable } from "@/components/organization/audit-log-table";
import { OrganizationStatsPanel } from "@/components/organization/organization-stats";
import { RoleBadge } from "@/components/organization/role-badge";
import { ErrorState } from "@/components/ui/error-state";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { typography } from "@/lib/constants/design-tokens";
import { ORGANIZATION_EMPTY_DASHBOARD_COPY } from "@/lib/organization-ui";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import type { OrganizationDashboard } from "@/types/organization";
import { Building2 } from "lucide-react";

export function OrganizationDashboardView() {
  const { isAuthenticated, isInitialized } = useAuth();
  const { activeOrganizationId } = useOrganizationStore();
  const [dashboard, setDashboard] = useState<OrganizationDashboard | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [unauthorized, setUnauthorized] = useState(false);

  async function load(orgId: string) {
    setLoading(true);
    setError(null);
    setUnauthorized(false);
    try {
      const data = await organizationService.getOrganizationDashboard(orgId);
      setDashboard(data);
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setUnauthorized(true);
        setDashboard(null);
      } else {
        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to load organization dashboard.",
        );
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (cancelled) return;
      if (!activeOrganizationId) {
        setLoading(false);
        setDashboard(null);
        return;
      }
      void load(activeOrganizationId);
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, activeOrganizationId]);

  if (!activeOrganizationId && !loading) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className={typography.pageTitle}>Organization</h1>
          <p className="mt-1 text-sm text-muted">
            Manage members, teams, and workspace access.
          </p>
        </div>
        <EmptyState
          icon={Building2}
          title={ORGANIZATION_EMPTY_DASHBOARD_COPY.noOrganizations}
          description="Create an organization from the sidebar switcher to get started."
        />
      </div>
    );
  }

  if (unauthorized) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className={typography.pageTitle}>Organization</h1>
        </div>
        <ErrorState
          title="Access denied"
          message={ORGANIZATION_EMPTY_DASHBOARD_COPY.unauthorized}
        />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className={typography.pageTitle}>Organization</h1>
        </div>
        <ErrorState message={error} onRetry={() => activeOrganizationId && void load(activeOrganizationId)} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          {loading ? (
            <Skeleton className="h-8 w-48" />
          ) : (
            <>
              <h1 className={typography.pageTitle}>
                {dashboard?.organization.name ?? "Organization"}
              </h1>
              <p className="mt-1 text-sm text-muted">
                {dashboard?.organization.description ??
                  "Organization overview and activity."}
              </p>
            </>
          )}
        </div>
        {dashboard?.organization.role ? (
          <RoleBadge role={dashboard.organization.role} />
        ) : null}
      </div>

      <OrganizationStatsPanel stats={dashboard?.stats ?? null} loading={loading} />

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-text">Recent activity</h2>
          <Link
            href="/organization/activity"
            className="text-sm text-primary hover:underline"
          >
            View all
          </Link>
        </div>
        <AuditLogTable
          events={dashboard?.recent_activity ?? []}
          loading={loading}
          emptyDescription={ORGANIZATION_EMPTY_DASHBOARD_COPY.noActivity}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Link
          href="/organization/members"
          className="rounded-lg border border-border bg-surface p-4 text-sm hover:border-primary/40"
        >
          <p className="font-medium text-text">Members</p>
          <p className="mt-1 text-muted">Invite and manage roles</p>
        </Link>
        <Link
          href="/organization/teams"
          className="rounded-lg border border-border bg-surface p-4 text-sm hover:border-primary/40"
        >
          <p className="font-medium text-text">Teams</p>
          <p className="mt-1 text-muted">Group members for access</p>
        </Link>
        <Link
          href="/organization/settings"
          className="rounded-lg border border-border bg-surface p-4 text-sm hover:border-primary/40"
        >
          <p className="font-medium text-text">Settings</p>
          <p className="mt-1 text-muted">General and security</p>
        </Link>
      </div>
    </div>
  );
}
