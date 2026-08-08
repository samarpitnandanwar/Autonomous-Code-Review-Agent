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
import { githubService } from "@/services/github";
import type { GitHubBranch } from "@/types/github";

interface GitHubBranchPickerProps {
  owner: string;
  repo: string;
  value: string;
  onChange: (branch: string, commitSha: string) => void;
}

export function GitHubBranchPicker({
  owner,
  repo,
  value,
  onChange,
}: GitHubBranchPickerProps) {
  const [branches, setBranches] = useState<GitHubBranch[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const result = await githubService.getBranches(owner, repo, {
          page: 1,
          per_page: 100,
        });
        if (cancelled) return;
        setBranches(result.items);
        if (result.items.length > 0) {
          const preferred =
            result.items.find((item) => item.name === value) ?? result.items[0];
          onChange(preferred.name, preferred.commit_sha);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load branches.",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // intentionally re-run when owner/repo change
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [owner, repo]);

  if (loading) {
    return <Skeleton className="h-10 w-full" />;
  }

  if (error) {
    return <p className="text-sm text-danger">{error}</p>;
  }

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
              {branch.protected ? " (protected)" : ""}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
