"use client";

import { useState } from "react";
import { Trash2, UserCog } from "lucide-react";

import { MemberRoleSelector } from "@/components/organization/member-role-selector";
import { RoleBadge } from "@/components/organization/role-badge";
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
import { formatRelativeTime } from "@/lib/utils";
import type { OrganizationMembership, OrganizationRole } from "@/types/organization";
import { Users } from "lucide-react";

export interface MemberTableProps {
  members: OrganizationMembership[];
  loading?: boolean;
  currentUserId?: string;
  canManage?: boolean;
  onRoleChange?: (userId: string, role: OrganizationRole) => Promise<void>;
  onRemove?: (userId: string) => Promise<void>;
  onTransferOwnership?: (userId: string) => Promise<void>;
}

export function MemberTable({
  members,
  loading = false,
  currentUserId,
  canManage = false,
  onRoleChange,
  onRemove,
  onTransferOwnership,
}: MemberTableProps) {
  const [removeTarget, setRemoveTarget] = useState<OrganizationMembership | null>(
    null,
  );
  const [transferTarget, setTransferTarget] =
    useState<OrganizationMembership | null>(null);
  const [busy, setBusy] = useState(false);

  if (loading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (members.length === 0) {
    return (
      <EmptyState
        icon={Users}
        title="No members yet"
        description="Invite teammates to collaborate on reviews and projects."
      />
    );
  }

  async function handleRoleChange(userId: string, role: OrganizationRole) {
    if (!onRoleChange) return;
    setBusy(true);
    try {
      await onRoleChange(userId, role);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="rounded-md border border-border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Teams</TableHead>
              <TableHead>Joined</TableHead>
              {canManage ? <TableHead className="w-[120px]">Actions</TableHead> : null}
            </TableRow>
          </TableHeader>
          <TableBody>
            {members.map((member) => {
              const isSelf = member.user_id === currentUserId;
              const isOwner = member.role === "OWNER";
              return (
                <TableRow key={member.user_id}>
                  <TableCell className="font-medium text-text">
                    {member.full_name}
                  </TableCell>
                  <TableCell className="text-muted">{member.email}</TableCell>
                  <TableCell>
                    {canManage && !isOwner && !isSelf && onRoleChange ? (
                      <MemberRoleSelector
                        value={member.role}
                        disabled={busy}
                        onChange={(role) =>
                          void handleRoleChange(member.user_id, role)
                        }
                      />
                    ) : (
                      <RoleBadge role={member.role} />
                    )}
                  </TableCell>
                  <TableCell className="text-muted">
                    {member.teams.length > 0
                      ? member.teams.join(", ")
                      : "—"}
                  </TableCell>
                  <TableCell className="text-muted">
                    {formatRelativeTime(member.joined_at)}
                  </TableCell>
                  {canManage ? (
                    <TableCell>
                      <div className="flex items-center gap-1">
                        {onTransferOwnership && !isOwner && !isSelf ? (
                          <IconButton
                            label="Transfer ownership"
                            onClick={() => setTransferTarget(member)}
                          >
                            <UserCog className="size-4" />
                          </IconButton>
                        ) : null}
                        {onRemove && !isOwner && !isSelf ? (
                          <IconButton
                            label="Remove member"
                            onClick={() => setRemoveTarget(member)}
                          >
                            <Trash2 className="size-4 text-danger" />
                          </IconButton>
                        ) : null}
                      </div>
                    </TableCell>
                  ) : null}
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>

      <Modal
        open={Boolean(removeTarget)}
        onOpenChange={(open) => !open && setRemoveTarget(null)}
        title="Remove member"
        description={
          removeTarget
            ? `Remove ${removeTarget.full_name} from this organization?`
            : undefined
        }
        confirmLabel="Remove"
        danger
        onConfirm={() => {
          if (removeTarget && onRemove) {
            void onRemove(removeTarget.user_id).then(() =>
              setRemoveTarget(null),
            );
          }
        }}
      />

      <Modal
        open={Boolean(transferTarget)}
        onOpenChange={(open) => !open && setTransferTarget(null)}
        title="Transfer ownership"
        description={
          transferTarget
            ? `Transfer ownership to ${transferTarget.full_name}? You will become an Admin.`
            : undefined
        }
        confirmLabel="Transfer"
        onConfirm={() => {
          if (transferTarget && onTransferOwnership) {
            void onTransferOwnership(transferTarget.user_id).then(() =>
              setTransferTarget(null),
            );
          }
        }}
      />
    </>
  );
}
