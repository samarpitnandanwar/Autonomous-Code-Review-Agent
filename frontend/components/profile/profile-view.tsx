"use client";

import { useMemo, useState } from "react";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { useAuth } from "@/hooks/use-auth";
import { typography } from "@/lib/constants/design-tokens";
import type { AuthUser } from "@/types/auth";

function fullNameFromUser(user: AuthUser): string {
  return `${user.first_name} ${user.last_name}`.trim();
}

function usernameFromEmail(email: string): string {
  const local = email.split("@")[0]?.trim();
  return local && local.length > 0 ? local : "—";
}

function formatMemberSince(isoDate: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

function initialsFromUser(user: AuthUser): string {
  const first = user.first_name.charAt(0);
  const last = user.last_name.charAt(0);
  const value = `${first}${last}`.toUpperCase();
  return value.trim().length > 0 ? value : "CG";
}

export function ProfileView() {
  const { user, isInitialized } = useAuth();
  const [draftFullName, setDraftFullName] = useState<string | null>(null);
  const [nameError, setNameError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const baselineName = user ? fullNameFromUser(user) : "";
  const fullName = draftFullName ?? baselineName;
  const displayName = baselineName;
  const initials = useMemo(
    () => (user ? initialsFromUser(user) : "CG"),
    [user],
  );
  const derivedUsername = useMemo(
    () => (user ? usernameFromEmail(user.email) : "—"),
    [user],
  );
  const isDirty = Boolean(user) && fullName.trim() !== baselineName;
  const canSave = Boolean(user) && isDirty && !saving;

  function handleCancel() {
    setDraftFullName(null);
    setNameError(null);
  }

  function handleChangeAvatar() {
    // TODO: Connect avatar upload when a user avatar storage/upload API exists.
    // No upload system is implemented yet — do not invent fake upload behavior.
    toast.error("Avatar upload is not available yet.");
  }

  async function handleSave() {
    const trimmed = fullName.trim();
    if (!trimmed) {
      setNameError("Full name is required.");
      return;
    }
    if (trimmed.length > 120) {
      setNameError("Full name must be 120 characters or fewer.");
      return;
    }
    setNameError(null);
    setSaving(true);
    try {
      // TODO: Persist profile changes when a backend update endpoint exists
      // (e.g. PATCH /api/v1/auth/me for first_name / last_name).
      // There is currently no profile update API — do not invent a fake endpoint.
      toast.error(
        "Profile updates are not available yet. Backend persistence still needs to be connected.",
      );
    } finally {
      setSaving(false);
    }
  }

  if (!isInitialized) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-6">
        <div>
          <Skeleton className="h-8 w-32" />
          <Skeleton className="mt-2 h-4 w-72" />
        </div>
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-56 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-6">
        <div>
          <h1 className={typography.pageTitle}>Profile</h1>
          <p className="mt-1 text-sm text-muted">
            Sign in to manage your personal account information.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Profile</h1>
        <p className="mt-1 text-sm text-muted">
          Manage your personal account information.
        </p>
      </div>

      <Card>
        <CardContent className="flex flex-col items-start gap-4 pt-6 sm:flex-row sm:items-center">
          <Avatar className="size-16 text-base">
            {user.avatar_url ? (
              <AvatarImage src={user.avatar_url} alt={displayName} />
            ) : null}
            <AvatarFallback className="text-base">{initials}</AvatarFallback>
          </Avatar>
          <div className="min-w-0 space-y-2">
            <p className="truncate text-lg font-semibold text-text">
              {displayName || "Your profile"}
            </p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleChangeAvatar}
            >
              Change avatar
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Personal Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="profile-full-name">Full name</Label>
            <Input
              id="profile-full-name"
              value={fullName}
              onChange={(event) => {
                setDraftFullName(event.target.value);
                if (nameError) setNameError(null);
              }}
              autoComplete="name"
              aria-invalid={Boolean(nameError)}
            />
            {nameError ? (
              <p className="text-xs text-danger">{nameError}</p>
            ) : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor="profile-email">Email</Label>
            <Input
              id="profile-email"
              value={user.email}
              readOnly
              disabled
              autoComplete="email"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="profile-username">Username</Label>
            <Input
              id="profile-username"
              value={derivedUsername}
              readOnly
              disabled
              aria-describedby="profile-username-hint"
            />
            <p id="profile-username-hint" className="text-xs text-muted">
              Derived from your email. Username updates are not supported yet.
            </p>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Account Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="profile-account-id">Account ID</Label>
            <Input
              id="profile-account-id"
              value={user.id}
              readOnly
              disabled
              className="font-mono text-xs sm:text-sm"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="profile-member-since">Member since</Label>
            <Input
              id="profile-member-since"
              value={formatMemberSince(user.created_at)}
              readOnly
              disabled
            />
          </div>
        </CardContent>
      </Card>

      <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <Button
          type="button"
          variant="outline"
          onClick={handleCancel}
          disabled={saving || !isDirty}
        >
          Cancel
        </Button>
        <Button
          type="button"
          onClick={() => void handleSave()}
          disabled={!canSave}
        >
          {saving ? "Saving…" : "Save changes"}
        </Button>
      </div>
    </div>
  );
}
