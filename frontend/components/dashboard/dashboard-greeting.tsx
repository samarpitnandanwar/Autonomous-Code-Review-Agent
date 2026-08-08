"use client";

import { useAuth } from "@/hooks/use-auth";
import { typography } from "@/lib/constants/design-tokens";

export function DashboardGreeting() {
  const { user } = useAuth();
  const firstName = user?.first_name ?? "Developer";

  return (
    <div className="space-y-2">
      <h1 className={typography.pageTitle}>Good morning, {firstName}</h1>
      <p className="max-w-2xl text-sm text-muted sm:text-base">
        Here&apos;s what&apos;s happening across your projects.
      </p>
    </div>
  );
}
