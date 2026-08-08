"use client";

import { useEffect, useState } from "react";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/config";
import { azureDevOpsService } from "@/services/azure-devops";
import type { AzureBranch } from "@/types/azure-devops";

interface AzureBranchPickerProps {
  organization: string;
  project: string;
  repositoryId: string;
  value: string;
  onChange: (branch: string, commitSha: string) => void;
}

export function AzureBranchPicker({
  organization,
  project,
  repositoryId,
  value,
  onChange,
}: AzureBranchPickerProps) {
  const [branches, setBranches] = useState<AzureBranch[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await azureDevOpsService.getBranches(
          organization,
          project,
          repositoryId,
        );
        if (cancelled) return;
        setBranches(result.items);
        if (result.items.length > 0) {
          const preferred =
            result.items.find((item) => item.name === value) ||
            result.items.find((item) => item.is_default) ||
            result.items[0];
          onChange(preferred.name, preferred.commit_sha);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof ApiError ? err.message : "Unable to load branches.",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [organization, project, repositoryId]);

  if (loading) return <Skeleton className="h-10 w-full" />;
  if (error) return <p className="text-sm text-danger">{error}</p>;
  if (branches.length === 0) {
    return <p className="text-sm text-muted">No branches available.</p>;
  }

  return (
    <div className="space-y-2">
      <Label className="normal-case tracking-normal text-sm">Branch</Label>
      <Select
        value={value}
        onValueChange={(next) => {
          const match = branches.find((item) => item.name === next);
          if (match) onChange(match.name, match.commit_sha);
        }}
      >
        <SelectTrigger aria-label="Select branch">
          <SelectValue placeholder="Select branch" />
        </SelectTrigger>
        <SelectContent>
          {branches.map((branch) => (
            <SelectItem key={branch.name} value={branch.name}>
              {branch.name}
              {branch.is_default ? " (default)" : ""}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
