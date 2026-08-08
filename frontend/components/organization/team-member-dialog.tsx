"use client";

import { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { IconButton } from "@/components/ui/icon-button";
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
import { ApiError } from "@/lib/api/config";
import { organizationService } from "@/services/organizations";
import type {
  OrganizationMembership,
  Team,
  TeamMembership,
} from "@/types/organization";
import { Users } from "lucide-react";

export interface TeamMemberDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  organizationId: string;
  team: Team;
  onChanged?: () => void;
}

export function TeamMemberDialog({
  open,
  onOpenChange,
  organizationId,
  team,
  onChanged,
}: TeamMemberDialogProps) {
  const [members, setMembers] = useState<TeamMembership[]>([]);
  const [orgMembers, setOrgMembers] = useState<OrganizationMembership[]>([]);
  const [selectedUserId, setSelectedUserId] = useState("");
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const [teamMembers, allMembers] = await Promise.all([
        organizationService.listTeamMembers(organizationId, team.id),
        organizationService.listMembers(organizationId, { page_size: 100 }),
      ]);
      setMembers(teamMembers);
      setOrgMembers(allMembers.items);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to load team members.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
  }, [open, organizationId, team.id]);

  const available = orgMembers.filter(
    (member) => !members.some((m) => m.user_id === member.user_id),
  );

  async function handleAdd() {
    if (!selectedUserId) return;
    setAdding(true);
    try {
      await organizationService.addTeamMember(
        organizationId,
        team.id,
        selectedUserId,
      );
      toast.success("Member added to team");
      setSelectedUserId("");
      await load();
      onChanged?.();
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to add member.",
      );
    } finally {
      setAdding(false);
    }
  }

  async function handleRemove(userId: string) {
    try {
      await organizationService.removeTeamMember(
        organizationId,
        team.id,
        userId,
      );
      toast.success("Member removed from team");
      await load();
      onChanged?.();
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to remove member.",
      );
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{team.name} members</DialogTitle>
          <DialogDescription>
            Manage which organization members belong to this team.
          </DialogDescription>
        </DialogHeader>

        <div className="flex gap-2">
          <Select
            value={selectedUserId}
            onValueChange={setSelectedUserId}
            disabled={adding || available.length === 0}
          >
            <SelectTrigger aria-label="Add member">
              <SelectValue placeholder="Select member to add" />
            </SelectTrigger>
            <SelectContent>
              {available.map((member) => (
                <SelectItem key={member.user_id} value={member.user_id}>
                  {member.full_name} ({member.email})
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button
            onClick={() => void handleAdd()}
            disabled={!selectedUserId || adding}
          >
            Add
          </Button>
        </div>

        {loading ? (
          <Skeleton className="h-24 w-full" />
        ) : members.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No team members"
            description="Add organization members to this team."
          />
        ) : (
          <div className="rounded-md border border-border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead className="w-[60px]" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {members.map((member) => (
                  <TableRow key={member.user_id}>
                    <TableCell className="font-medium">
                      {member.full_name}
                    </TableCell>
                    <TableCell className="text-muted">
                      {member.email}
                    </TableCell>
                    <TableCell>
                      <IconButton
                        label="Remove from team"
                        onClick={() => void handleRemove(member.user_id)}
                      >
                        <Trash2 className="size-4 text-danger" />
                      </IconButton>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
