"use client";

import { useEffect, useState } from "react";

import { InvitationDialog } from "@/components/organization/invitation-dialog";
import { MemberTable } from "@/components/organization/member-table";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/error-state";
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
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import type {
  Invitation,
  OrganizationMembership,
  OrganizationRole,
} from "@/types/organization";
import { formatRelativeTime } from "@/lib/utils";

export function OrganizationMembersView() {
  const { user, isAuthenticated, isInitialized } = useAuth();
  const { activeOrganizationId } = useOrganizationStore();
  const [members, setMembers] = useState<OrganizationMembership[]>([]);
  const [invitations, setInvitations] = useState<Invitation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [canManage, setCanManage] = useState(false);

  async function load(orgId: string) {
    setLoading(true);
    setError(null);
    try {
      const [memberPage, invitationPage, org] = await Promise.all([
        organizationService.listMembers(orgId, { page_size: 100 }),
        organizationService.listInvitations(orgId, { page_size: 50 }),
        organizationService.getOrganization(orgId),
      ]);
      setMembers(memberPage.items);
      setInvitations(
        invitationPage.items.filter(
          (item) => !item.accepted_at && !item.revoked_at,
        ),
      );
      setCanManage(org.role === "OWNER" || org.role === "ADMIN");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load members.",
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

  async function handleInvite(email: string, role: OrganizationRole) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.createInvitation(activeOrganizationId, {
        email,
        role,
      });
      toast.success("Invitation sent");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to send invitation.",
      );
      throw err;
    }
  }

  async function handleRoleChange(userId: string, role: OrganizationRole) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.updateMemberRole(
        activeOrganizationId,
        userId,
        role,
      );
      toast.success("Role updated");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to update role.",
      );
    }
  }

  async function handleRemove(userId: string) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.removeMember(activeOrganizationId, userId);
      toast.success("Member removed");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to remove member.",
      );
    }
  }

  async function handleTransfer(userId: string) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.transferOwnership(activeOrganizationId, userId);
      toast.success("Ownership transferred");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to transfer ownership.",
      );
    }
  }

  async function revokeInvitation(invitationId: string) {
    if (!activeOrganizationId) return;
    try {
      await organizationService.revokeInvitation(
        activeOrganizationId,
        invitationId,
      );
      toast.success("Invitation revoked");
      await load(activeOrganizationId);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to revoke invitation.",
      );
    }
  }

  if (!activeOrganizationId) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Members</h1>
        <p className="text-sm text-muted">Select an organization first.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className={typography.pageTitle}>Members</h1>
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
          <h1 className={typography.pageTitle}>Members</h1>
          <p className="mt-1 text-sm text-muted">
            Manage organization membership and invitations.
          </p>
        </div>
        {canManage ? (
          <Button onClick={() => setInviteOpen(true)}>Invite member</Button>
        ) : null}
      </div>

      {loading ? (
        <Skeleton className="h-48 w-full" />
      ) : (
        <MemberTable
          members={members}
          currentUserId={user?.id}
          canManage={canManage}
          onRoleChange={handleRoleChange}
          onRemove={handleRemove}
          onTransferOwnership={
            canManage && members.some((m) => m.role === "OWNER" && m.user_id === user?.id)
              ? handleTransfer
              : undefined
          }
        />
      )}

      {canManage && invitations.length > 0 ? (
        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-text">Pending invitations</h2>
          <div className="rounded-md border border-border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Email</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Expires</TableHead>
                  <TableHead />
                </TableRow>
              </TableHeader>
              <TableBody>
                {invitations.map((invitation) => (
                  <TableRow key={invitation.id}>
                    <TableCell>{invitation.email}</TableCell>
                    <TableCell>{invitation.role}</TableCell>
                    <TableCell className="text-muted">
                      {formatRelativeTime(invitation.expires_at)}
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void revokeInvitation(invitation.id)}
                      >
                        Revoke
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </div>
      ) : null}

      <InvitationDialog
        open={inviteOpen}
        onOpenChange={setInviteOpen}
        onSubmit={handleInvite}
      />
    </div>
  );
}
