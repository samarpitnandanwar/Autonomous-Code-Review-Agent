"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { CheckCircle2, Loader2 } from "lucide-react";

import { ErrorState } from "@/components/ui/error-state";
import { Button } from "@/components/ui/button";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { organizationService } from "@/services/organizations";
import { useOrganizationStore } from "@/store/organization-store";

export default function AcceptInvitationContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const { isAuthenticated, isInitialized } = useAuth();
  const { setActiveOrganizationId } = useOrganizationStore();
  const [status, setStatus] = useState<"loading" | "success" | "error">(
    "loading",
  );
  const [message, setMessage] = useState<string | null>(null);
  const [organizationName, setOrganizationName] = useState<string | null>(null);

  useEffect(() => {
    if (!isInitialized) return;
    if (!isAuthenticated) {
      const next = token
        ? `/invitations/accept?token=${encodeURIComponent(token)}`
        : "/invitations/accept";
      router.replace(`/login?next=${encodeURIComponent(next)}`);
      return;
    }
    if (!token) {
      setStatus("error");
      setMessage("Missing invitation token.");
      return;
    }

    let cancelled = false;
    void organizationService.acceptInvitation(token)
      .then((result) => {
        if (cancelled) return;
        setOrganizationName(result.organization.name);
        setActiveOrganizationId(result.organization.id);
        setStatus("success");
      })
      .catch((err) => {
        if (cancelled) return;
        setStatus("error");
        setMessage(
          err instanceof ApiError
            ? err.message
            : "Unable to accept invitation.",
        );
      });

    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, token, router, setActiveOrganizationId]);

  return (
    <div className="mx-auto max-w-lg space-y-6 py-8">
      <div>
        <h1 className={typography.pageTitle}>Accept invitation</h1>
        <p className="mt-1 text-sm text-muted">
          Join an organization on CodeGuardian.
        </p>
      </div>

      {status === "loading" ? (
        <div className="flex items-center gap-2 text-sm text-muted">
          <Loader2 className="size-4 animate-spin" />
          Accepting invitation…
        </div>
      ) : null}

      {status === "success" ? (
        <div className="rounded-lg border border-success/30 bg-success/5 p-6 text-center">
          <CheckCircle2 className="mx-auto mb-3 size-8 text-success" />
          <p className="font-medium text-text">
            You joined {organizationName ?? "the organization"}.
          </p>
          <Button
            className="mt-4"
            onClick={() => router.push("/organization")}
          >
            Go to organization
          </Button>
        </div>
      ) : null}

      {status === "error" ? (
        <ErrorState
          title="Invitation failed"
          message={message ?? "This invitation is invalid or expired."}
          onRetry={
            token
              ? () => {
                  setStatus("loading");
                  void organizationService
                    .acceptInvitation(token)
                    .then((result) => {
                      setOrganizationName(result.organization.name);
                      setActiveOrganizationId(result.organization.id);
                      setStatus("success");
                    })
                    .catch((err) => {
                      setStatus("error");
                      setMessage(
                        err instanceof ApiError
                          ? err.message
                          : "Unable to accept invitation.",
                      );
                    });
                }
              : undefined
          }
        />
      ) : null}
    </div>
  );
}
