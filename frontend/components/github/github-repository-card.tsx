"use client";

import { GitBranch, Lock, Unlock } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { formatRelativeTime } from "@/lib/utils";
import type { GitHubRepository } from "@/types/github";

interface GitHubRepositoryCardProps {
  repository: GitHubRepository;
  selected?: boolean;
  onSelect: (repository: GitHubRepository) => void;
}

export function GitHubRepositoryCard({
  repository,
  selected = false,
  onSelect,
}: GitHubRepositoryCardProps) {
  return (
    <Card
      className={
        selected
          ? "border-accent bg-accent/5"
          : "border-border hover:border-accent/40"
      }
    >
      <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="truncate font-medium text-text">{repository.full_name}</p>
            {repository.private ? (
              <span className="inline-flex items-center gap-1 text-xs text-muted">
                <Lock className="size-3" />
                Private
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 text-xs text-muted">
                <Unlock className="size-3" />
                Public
              </span>
            )}
          </div>
          <p className="line-clamp-2 text-sm text-muted">
            {repository.description || "No description"}
          </p>
          <div className="flex flex-wrap gap-3 text-xs text-muted">
            <span className="inline-flex items-center gap-1">
              <GitBranch className="size-3" />
              {repository.default_branch}
            </span>
            {repository.language ? <span>{repository.language}</span> : null}
            {repository.updated_at ? (
              <span>Updated {formatRelativeTime(repository.updated_at)}</span>
            ) : null}
          </div>
        </div>
        <Button
          type="button"
          size="sm"
          variant={selected ? "default" : "outline"}
          onClick={() => onSelect(repository)}
        >
          {selected ? "Selected" : "Select"}
        </Button>
      </CardContent>
    </Card>
  );
}
