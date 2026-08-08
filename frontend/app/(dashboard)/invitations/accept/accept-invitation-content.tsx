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

    let cancelled = false;
    void Promise.resolve().then(() => {
      if (cancelled) return;
      if (!token) {
        setStatus("error");
        setMessage("Missing invitation token.");
        return;
      }
      void organizationService
        .acceptInvitation(token)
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
          <Loader2 className="size-4 animate-spin" aria-hidden />
          Accepting invitation…
        </div>
      ) : null}

      {status === "success" ? (
        <div className="space-y-4 rounded-lg border border-border bg-card p-6">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="mt-0.5 size-5 text-success" aria-hidden />
            <div>
              <p className="font-medium text-text">You joined {organizationName}</p>
              <p className="mt-1 text-sm text-muted">
                Your organization membership is active.
              </p>
            </div>
          </div>
          <Button onClick={() => router.push("/organization")}>
            Go to organization
          </Button>
        </div>
      ) : null}

      {status === "error" ? (
        <ErrorState
          message={message ?? "Unable to accept invitation."}
          onRetry={
            token
              ? () => {
                  setStatus("loading");
                  setMessage(null);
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
