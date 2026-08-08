"use client";

import { useEffect, useState } from "react";

import { RoleBadge } from "@/components/organization/role-badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "@/components/ui/toast";
import { getProjectRoleLabel } from "@/lib/organization-ui";
import { ApiError } from "@/lib/api/config";
import { organizationService } from "@/services/organizations";
import type {
  ProjectAccess,
  ProjectRole,
  ProjectVisibility,
} from "@/types/organization";

const PROJECT_ROLES: ProjectRole[] = [
  "PROJECT_ADMIN",
  "PROJECT_REVIEWER",
  "PROJECT_VIEWER",
];

export interface ProjectAccessPanelProps {
  projectId: string;
  canManage?: boolean;
}

export function ProjectAccessPanel({
  projectId,
  canManage = false,
}: ProjectAccessPanelProps) {
  const [access, setAccess] = useState<ProjectAccess | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await organizationService.getProjectAccess(projectId);
      setAccess(data);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load project access.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  async function saveVisibility(visibility: ProjectVisibility) {
    if (!access) return;
    setSaving(true);
    try {
      const updated = await organizationService.updateProjectAccess(projectId, {
        visibility,
      });
      setAccess(updated);
      toast.success("Visibility updated");
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to update visibility.",
      );
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <Skeleton className="h-48 w-full" />;
  }

  if (error) {
    return <ErrorState message={error} onRetry={() => void load()} />;
  }

  if (!access) return null;

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle>Visibility</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <Label>Who can access this project</Label>
          <Select
            value={access.visibility}
            onValueChange={(value) =>
              void saveVisibility(value as ProjectVisibility)
            }
            disabled={!canManage || saving}
          >
            <SelectTrigger aria-label="Project visibility">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="PRIVATE">Private — explicit access only</SelectItem>
              <SelectItem value="ORGANIZATION">
                Organization — all members can view
              </SelectItem>
            </SelectContent>
          </Select>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Team access</CardTitle>
        </CardHeader>
        <CardContent>
          {access.teams.length === 0 ? (
            <p className="text-sm text-muted">No team grants configured.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Team</TableHead>
                  <TableHead>Role</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {access.teams.map((entry) => (
                  <TableRow key={entry.team_id}>
                    <TableCell>{entry.team_name}</TableCell>
                    <TableCell>
                      <RoleBadge role={entry.role} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Member access</CardTitle>
        </CardHeader>
        <CardContent>
          {access.members.length === 0 ? (
            <p className="text-sm text-muted">No direct member grants.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Member</TableHead>
                  <TableHead>Role</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {access.members.map((entry) => (
                  <TableRow key={entry.user_id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{entry.full_name}</p>
                        <p className="text-xs text-muted">{entry.email}</p>
                      </div>
                    </TableCell>
                    <TableCell>
                      <RoleBadge role={entry.role} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {canManage ? (
        <p className="text-xs text-muted">
          Project role options:{" "}
          {PROJECT_ROLES.map((role) => getProjectRoleLabel(role)).join(", ")}.
          Full access editing is available from project settings workflows.
        </p>
      ) : null}
    </div>
  );
}
