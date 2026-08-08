"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import type { Organization, SessionInfo } from "@/types/organization";

export function OrganizationSettingsView() {
  const router = useRouter();
  const { isAuthenticated, isInitialized, logoutAll } = useAuth();
  const { activeOrganizationId } = useOrganizationStore();
  const [organization, setOrganization] = useState<Organization | null>(null);
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [canManage, setCanManage] = useState(false);

  async function load(orgId: string) {
    setLoading(true);
    setError(null);
    try {
      const [org, sessionList] = await Promise.all([
        organizationService.getOrganization(orgId),
        organizationService.listSessions(),
      ]);
      setOrganization(org);
      setName(org.name);
      setDescription(org.description ?? "");
      setSessions(sessionList);
      setCanManage(org.role === "OWNER" || org.role === "ADMIN");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load settings.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && activeOrganizationId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load(activeOrganizationId);
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, activeOrganizationId]);

  async function handleSave() {
    if (!activeOrganizationId) return;
    setSaving(true);
    try {
      const updated = await organizationService.updateOrganization(
        activeOrganizationId,
        {
          name: name.trim(),
          description: description.trim() || undefined,
        },
      );
      setOrganization(updated);
      toast.success("Organization updated");
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to save changes.",
      );
    } finally {
      setSaving(false);
    }
  }

  async function revokeSession(sessionId: string) {
    try {
      await organizationService.revokeSession(sessionId);
      toast.success("Session revoked");
      if (activeOrganizationId) await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to revoke session.",
      );
    }
  }

  async function logoutOtherSessions() {
    const others = sessions.filter((s) => !s.is_current);
    for (const session of others) {
      await organizationService.revokeSession(session.id);
    }
    toast.success("Other sessions signed out");
    if (activeOrganizationId) await load(activeOrganizationId);
  }

  async function logoutAllSessions() {
    await logoutAll();
    toast.success("Signed out of all sessions");
    router.replace("/login");
  }

  if (!activeOrganizationId) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Organization settings</h1>
        <p className="text-sm text-muted">Select an organization first.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Organization settings</h1>
        <ErrorState
          message={error}
          onRetry={() => void load(activeOrganizationId)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Organization settings</h1>
        <p className="mt-1 text-sm text-muted">
          General settings, membership links, and security.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>General</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {loading ? (
            <Skeleton className="h-24 w-full" />
          ) : (
            <>
              <div className="space-y-2">
                <Label htmlFor="org-settings-name">Name</Label>
                <Input
                  id="org-settings-name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  disabled={!canManage}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="org-settings-description">Description</Label>
                <Textarea
                  id="org-settings-description"
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  rows={3}
                  disabled={!canManage}
                />
              </div>
              {canManage ? (
                <Button onClick={() => void handleSave()} disabled={saving}>
                  Save changes
                </Button>
              ) : null}
              {organization ? (
                <p className="text-xs text-muted">Slug: {organization.slug}</p>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Members & teams</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button variant="outline" asChild>
            <Link href="/organization/members">Manage members</Link>
          </Button>
          <Button variant="outline" asChild>
            <Link href="/organization/teams">Manage teams</Link>
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Integrations</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted">
            Source provider connections are managed per workspace on the{" "}
            <Link href="/integrations" className="text-primary hover:underline">
              Integrations
            </Link>{" "}
            page. Organization membership controls who can use connected
            providers within this org.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Security</CardTitle>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => void logoutOtherSessions()}
              disabled={sessions.filter((s) => !s.is_current).length === 0}
            >
              Sign out other sessions
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => void logoutAllSessions()}
            >
              Sign out all sessions
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <Skeleton className="h-24 w-full" />
          ) : sessions.length === 0 ? (
            <p className="text-sm text-muted">No active sessions.</p>
          ) : (
            <div className="rounded-md border border-border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Device</TableHead>
                    <TableHead>IP</TableHead>
                    <TableHead>Last used</TableHead>
                    <TableHead />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {sessions.map((session) => (
                    <TableRow key={session.id}>
                      <TableCell>
                        {session.user_agent ?? "Unknown device"}
                        {session.is_current ? (
                          <span className="ml-2 text-xs text-primary">
                            Current
                          </span>
                        ) : null}
                      </TableCell>
                      <TableCell className="text-muted">
                        {session.ip_address ?? "—"}
                      </TableCell>
                      <TableCell className="text-muted">
                        {session.last_used_at
                          ? formatRelativeTime(session.last_used_at)
                          : formatRelativeTime(session.created_at)}
                      </TableCell>
                      <TableCell>
                        {!session.is_current ? (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => void revokeSession(session.id)}
                          >
                            Revoke
                          </Button>
                        ) : null}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
