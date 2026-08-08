"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/config";
import { azureDevOpsService } from "@/services/azure-devops";
import type { AzureRepository } from "@/types/azure-devops";

interface AzureRepositoryPickerProps {
  organization: string;
  project: string;
  selectedId?: string | null;
  onSelect: (repository: AzureRepository) => void;
}

export function AzureRepositoryPicker({
  organization,
  project,
  selectedId,
  onSelect,
}: AzureRepositoryPickerProps) {
  const [items, setItems] = useState<AzureRepository[]>([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load(nextQuery: string) {
    setLoading(true);
    setError(null);
    try {
      const result = await azureDevOpsService.getRepositories(
        organization,
        project,
        { search: nextQuery || undefined },
      );
      setItems(result.items);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load repositories.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!organization || !project) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load("");
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [organization, project]);

  return (
    <div className="space-y-4">
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(search.trim());
          void load(search.trim());
        }}
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
          <Input
            className="pl-9"
            placeholder="Search repositories"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search repositories"
          />
        </div>
        <Button type="submit" variant="outline">
          Search
        </Button>
      </form>

      {error ? (
        <ErrorState
          title="Unable to load repositories"
          message={error}
          onRetry={() => void load(query)}
        />
      ) : null}

      {loading && items.length === 0 ? <Skeleton className="h-24 w-full" /> : null}

      {!loading && !error && items.length === 0 ? (
        <EmptyState
          title="No repositories found"
          description="This Azure project has no Git repositories matching your search."
        />
      ) : null}

      <div className="space-y-2">
        {items.map((repo) => (
          <button
            key={repo.id}
            type="button"
            className={`w-full rounded-lg border px-4 py-3 text-left transition ${
              selectedId === repo.id
                ? "border-accent bg-accent/5"
                : "border-border hover:border-accent/40"
            }`}
            onClick={() => onSelect(repo)}
          >
            <p className="font-medium text-text">{repo.name}</p>
            <p className="mt-1 truncate text-xs text-muted font-mono">
              {repo.web_url || repo.url || repo.id}
            </p>
            <p className="mt-2 text-xs text-muted">
              Default branch · {repo.default_branch}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}
