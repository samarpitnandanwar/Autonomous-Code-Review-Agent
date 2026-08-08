"use client";

import { useEffect, useState } from "react";

import { AuditLogTable } from "@/components/organization/audit-log-table";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/error-state";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import type { AuditEvent } from "@/types/organization";

export function OrganizationActivityView() {
  const { isAuthenticated, isInitialized } = useAuth();
  const { activeOrganizationId } = useOrganizationStore();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load(orgId: string, nextPage = page) {
    setLoading(true);
    setError(null);
    try {
      const result = await organizationService.listActivity(orgId, {
        page: nextPage,
        page_size: 25,
      });
      setEvents(result.items);
      setPage(result.page);
      setTotalPages(result.total_pages);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load activity.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && activeOrganizationId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load(activeOrganizationId, 1);
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, activeOrganizationId]);

  if (!activeOrganizationId) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Activity</h1>
        <p className="text-sm text-muted">Select an organization first.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Activity</h1>
        <ErrorState
          message={error}
          onRetry={() => void load(activeOrganizationId, page)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Activity</h1>
        <p className="mt-1 text-sm text-muted">
          Audit log of organization actions and changes.
        </p>
      </div>

      <AuditLogTable events={events} loading={loading} />

      {totalPages > 1 ? (
        <div className="flex items-center justify-between">
          <Button
            variant="outline"
            disabled={page <= 1 || loading}
            onClick={() => void load(activeOrganizationId, page - 1)}
          >
            Previous
          </Button>
          <p className="text-sm text-muted">
            Page {page} of {totalPages}
          </p>
          <Button
            variant="outline"
            disabled={page >= totalPages || loading}
            onClick={() => void load(activeOrganizationId, page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
