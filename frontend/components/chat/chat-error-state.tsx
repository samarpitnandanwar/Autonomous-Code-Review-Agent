"use client";

import { ErrorState } from "@/components/ui/error-state";

export function ChatErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <ErrorState
      title="Chat unavailable"
      message={message}
      onRetry={onRetry}
    />
  );
}
