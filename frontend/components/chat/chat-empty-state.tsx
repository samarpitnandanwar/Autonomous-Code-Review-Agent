"use client";

import { Bot } from "lucide-react";

import { EmptyState } from "@/components/ui/empty-state";

export function ChatEmptyState() {
  return (
    <EmptyState
      icon={Bot}
      title="Ask CodeGuardian"
      description="Select a project, review, or finding, then ask about security, fixes, tests, or architecture."
    />
  );
}
