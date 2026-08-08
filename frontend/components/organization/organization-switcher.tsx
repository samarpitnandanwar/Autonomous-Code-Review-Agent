"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Building2, ChevronsUpDown, Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { useAuth } from "@/hooks/use-auth";
import { ApiError } from "@/lib/api/config";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";
import { useUIStore } from "@/store/ui-store";
import type { Organization } from "@/types/organization";
import { cn } from "@/lib/utils";

export function OrganizationSwitcher() {
  const { isAuthenticated, isInitialized } = useAuth();
  const { activeOrganizationId, setActiveOrganizationId } =
    useOrganizationStore();
  const { sidebarCollapsed } = useUIStore();
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [name, setName] = useState("");
  const [creating, setCreating] = useState(false);

  const active =
    organizations.find((org) => org.id === activeOrganizationId) ??
    organizations[0] ??
    null;

  async function loadOrganizations() {
    setLoading(true);
    try {
      const items = await organizationService.listOrganizations();
      setOrganizations(items);
      if (items.length === 0) {
        setActiveOrganizationId(null);
      } else if (
        !activeOrganizationId ||
        !items.some((org) => org.id === activeOrganizationId)
      ) {
        setActiveOrganizationId(items[0].id);
      }
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to load organizations.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void loadOrganizations();
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated]);

  async function handleCreate() {
    if (!name.trim()) return;
    setCreating(true);
    try {
      const org = await organizationService.createOrganization({
        name: name.trim(),
      });
      toast.success("Organization created");
      setName("");
      setCreateOpen(false);
      await loadOrganizations();
      setActiveOrganizationId(org.id);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to create organization.",
      );
    } finally {
      setCreating(false);
    }
  }

  if (loading) {
    return (
      <div className="px-2 py-3">
        <Skeleton className="h-9 w-full" />
      </div>
    );
  }

  return (
    <>
      <div className="px-2 py-3">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="outline"
              className={cn(
                "w-full justify-between gap-2 border-border bg-card",
                sidebarCollapsed && "lg:px-2",
              )}
              aria-label="Switch organization"
            >
              <span className="flex min-w-0 items-center gap-2">
                <Building2 className="size-4 shrink-0 text-primary" />
                <span
                  className={cn(
                    "truncate text-sm",
                    sidebarCollapsed && "lg:hidden",
                  )}
                >
                  {active?.name ?? "No organization"}
                </span>
              </span>
              <ChevronsUpDown
                className={cn(
                  "size-4 shrink-0 opacity-60",
                  sidebarCollapsed && "lg:hidden",
                )}
              />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-56">
            <DropdownMenuLabel>Organizations</DropdownMenuLabel>
            <DropdownMenuSeparator />
            {organizations.length === 0 ? (
              <div className="px-2 py-2 text-sm text-muted">
                No organizations yet.
              </div>
            ) : (
              organizations.map((org) => (
                <DropdownMenuItem
                  key={org.id}
                  onClick={() => setActiveOrganizationId(org.id)}
                  className={cn(
                    org.id === active?.id && "bg-primary/10 text-text",
                  )}
                >
                  <span className="truncate">{org.name}</span>
                </DropdownMenuItem>
              ))
            )}
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => setCreateOpen(true)}>
              <Plus className="size-4" />
              Create organization
            </DropdownMenuItem>
            <DropdownMenuItem asChild>
              <Link href="/organization">Organization dashboard</Link>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create organization</DialogTitle>
            <DialogDescription>
              Organizations group projects, teams, and members for your
              workspace.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="org-name">Name</Label>
            <Input
              id="org-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Acme Engineering"
            />
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setCreateOpen(false)}
              disabled={creating}
            >
              Cancel
            </Button>
            <Button onClick={() => void handleCreate()} disabled={creating}>
              Create
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
