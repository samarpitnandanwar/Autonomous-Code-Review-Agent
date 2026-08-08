"use client";

import { useEffect, useState } from "react";

import { TeamTable } from "@/components/organization/team-table";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import type { Team } from "@/types/organization";

export function OrganizationTeamsView() {
  const { isAuthenticated, isInitialized } = useAuth();
  const { activeOrganizationId } = useOrganizationStore();
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [canManage, setCanManage] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editing, setEditing] = useState<Team | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function load(orgId: string) {
    setLoading(true);
    setError(null);
    try {
      const [teamPage, org] = await Promise.all([
        organizationService.listTeams(orgId, { page_size: 100 }),
        organizationService.getOrganization(orgId),
      ]);
      setTeams(teamPage.items);
      setCanManage(org.role === "OWNER" || org.role === "ADMIN");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load teams.",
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

  function openCreate() {
    setEditing(null);
    setName("");
    setDescription("");
    setDialogOpen(true);
  }

  function openEdit(team: Team) {
    setEditing(team);
    setName(team.name);
    setDescription(team.description ?? "");
    setDialogOpen(true);
  }

  async function handleSubmit() {
    if (!activeOrganizationId || !name.trim()) return;
    setSubmitting(true);
    try {
      if (editing) {
        await organizationService.updateTeam(activeOrganizationId, editing.id, {
          name: name.trim(),
          description: description.trim() || undefined,
        });
        toast.success("Team updated");
      } else {
        await organizationService.createTeam(activeOrganizationId, {
          name: name.trim(),
          description: description.trim() || undefined,
        });
        toast.success("Team created");
      }
      setDialogOpen(false);
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to save team.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(teamId: string) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.deleteTeam(activeOrganizationId, teamId);
      toast.success("Team deleted");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to delete team.",
      );
    }
  }

  if (!activeOrganizationId) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Teams</h1>
        <p className="text-sm text-muted">Select an organization first.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Teams</h1>
        <ErrorState
          message={error}
          onRetry={() => void load(activeOrganizationId)}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className={typography.pageTitle}>Teams</h1>
          <p className="mt-1 text-sm text-muted">
            Organize members and assign project access by team.
          </p>
        </div>
        {canManage ? (
          <Button onClick={openCreate}>Create team</Button>
        ) : null}
      </div>

      <TeamTable
        teams={teams}
        loading={loading}
        canManage={canManage}
        organizationId={activeOrganizationId}
        onCreate={canManage ? openCreate : undefined}
        onEdit={canManage ? openEdit : undefined}
        onDelete={canManage ? handleDelete : undefined}
        onMembersChanged={() => void load(activeOrganizationId)}
      />

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? "Edit team" : "Create team"}</DialogTitle>
            <DialogDescription>
              Teams help manage project access for groups of members.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="team-name">Name</Label>
              <Input
                id="team-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="team-description">Description</Label>
              <Textarea
                id="team-description"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={3}
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setDialogOpen(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button onClick={() => void handleSubmit()} disabled={submitting}>
              {editing ? "Save" : "Create"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
