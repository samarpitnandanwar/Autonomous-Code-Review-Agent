"use client";

import { useState } from "react";
import { Pencil, Trash2, Users } from "lucide-react";

import { TeamMemberDialog } from "@/components/organization/team-member-dialog";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { IconButton } from "@/components/ui/icon-button";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Team } from "@/types/organization";

export interface TeamTableProps {
  teams: Team[];
  loading?: boolean;
  canManage?: boolean;
  organizationId: string;
  onCreate?: () => void;
  onEdit?: (team: Team) => void;
  onDelete?: (teamId: string) => Promise<void>;
  onMembersChanged?: () => void;
}

export function TeamTable({
  teams,
  loading = false,
  canManage = false,
  organizationId,
  onCreate,
  onEdit,
  onDelete,
  onMembersChanged,
}: TeamTableProps) {
  const [deleteTarget, setDeleteTarget] = useState<Team | null>(null);
  const [membersTeam, setMembersTeam] = useState<Team | null>(null);

  if (loading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (teams.length === 0) {
    return (
      <EmptyState
        icon={Users}
        title="No teams yet"
        description="Create teams to group members and manage project access."
        actionLabel={canManage && onCreate ? "Create team" : undefined}
        onAction={onCreate}
      />
    );
  }

  return (
    <>
      {canManage && onCreate ? (
        <div className="mb-4 flex justify-end">
          <Button onClick={onCreate}>Create team</Button>
        </div>
      ) : null}

      <div className="rounded-md border border-border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Members</TableHead>
              <TableHead>Projects</TableHead>
              <TableHead>Description</TableHead>
              {canManage ? <TableHead className="w-[120px]">Actions</TableHead> : null}
            </TableRow>
          </TableHeader>
          <TableBody>
            {teams.map((team) => (
              <TableRow key={team.id}>
                <TableCell className="font-medium text-text">
                  {team.name}
                  <span className="ml-2 text-xs text-muted">{team.slug}</span>
                </TableCell>
                <TableCell>{team.member_count}</TableCell>
                <TableCell>{team.project_count}</TableCell>
                <TableCell className="max-w-xs truncate text-muted">
                  {team.description ?? "—"}
                </TableCell>
                {canManage ? (
                  <TableCell>
                    <div className="flex items-center gap-1">
                      <IconButton
                        label="Manage members"
                        onClick={() => setMembersTeam(team)}
                      >
                        <Users className="size-4" />
                      </IconButton>
                      {onEdit ? (
                        <IconButton
                          label="Edit team"
                          onClick={() => onEdit(team)}
                        >
                          <Pencil className="size-4" />
                        </IconButton>
                      ) : null}
                      {onDelete ? (
                        <IconButton
                          label="Delete team"
                          onClick={() => setDeleteTarget(team)}
                        >
                          <Trash2 className="size-4 text-danger" />
                        </IconButton>
                      ) : null}
                    </div>
                  </TableCell>
                ) : null}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {membersTeam ? (
        <TeamMemberDialog
          open={Boolean(membersTeam)}
          onOpenChange={(open) => !open && setMembersTeam(null)}
          organizationId={organizationId}
          team={membersTeam}
          onChanged={() => {
            onMembersChanged?.();
          }}
        />
      ) : null}

      <Modal
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="Delete team"
        description={
          deleteTarget
            ? `Delete team "${deleteTarget.name}"? Members will lose team-based project access.`
            : undefined
        }
        confirmLabel="Delete"
        danger
        onConfirm={() => {
          if (deleteTarget && onDelete) {
            void onDelete(deleteTarget.id).then(() => setDeleteTarget(null));
          }
        }}
      />
    </>
  );
}
