"use client";

import { Cloud } from "lucide-react";

import { Button } from "@/components/ui/button";

interface AzureDevOpsConnectButtonProps {
  onClick: () => void;
  loading?: boolean;
  disabled?: boolean;
  label?: string;
}

export function AzureDevOpsConnectButton({
  onClick,
  loading = false,
  disabled = false,
  label = "Connect Azure DevOps",
}: AzureDevOpsConnectButtonProps) {
  return (
    <Button type="button" onClick={onClick} disabled={disabled || loading}>
      <Cloud className="size-4" />
      {loading ? "Redirecting..." : label}
    </Button>
  );
}
