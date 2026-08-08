"use client";

import { FolderGit2 } from "lucide-react";

import { Button } from "@/components/ui/button";

interface GitHubConnectButtonProps {
  onClick: () => void;
  loading?: boolean;
  disabled?: boolean;
  label?: string;
}

export function GitHubConnectButton({
  onClick,
  loading = false,
  disabled = false,
  label = "Connect GitHub",
}: GitHubConnectButtonProps) {
  return (
    <Button type="button" onClick={onClick} disabled={disabled || loading}>
      <FolderGit2 className="size-4" />
      {loading ? "Redirecting..." : label}
    </Button>
  );
}
