"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";

import { GitHubRepositoryCard } from "@/components/github/github-repository-card";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/config";
import { githubService } from "@/services/github";
import type { GitHubRepository } from "@/types/github";

interface GitHubRepositoryPickerProps {
  selectedId?: string | null;
  onSelect: (repository: GitHubRepository) => void;
}

export function GitHubRepositoryPicker({
  selectedId,
  onSelect,
}: GitHubRepositoryPickerProps) {
  const [items, setItems] = useState<GitHubRepository[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load(nextPage: number, nextQuery: string, append = false) {
    setLoading(true);
    setError(null);
    try {
      const result = await githubService.getRepositories({
        page: nextPage,
        per_page: 20,
        search: nextQuery || undefined,
      });
      setItems((current) =>
        append ? [...current, ...result.items] : result.items,
      );
      setPage(result.page);
      setHasMore(result.has_more);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load GitHub repositories.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load(1, "");
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <form
        className="flex shrink-0 gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(search.trim());
          void load(1, search.trim());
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
          onRetry={() => void load(page, query)}
        />
      ) : null}

      {!error && loading && items.length === 0 ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      ) : null}

      {!error && !loading && items.length === 0 ? (
        <EmptyState
          title="No repositories found"
          description="Try another search, or make sure GitHub granted repository access."
        />
      ) : null}

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain pr-1">
        {items.map((repo) => (
          <GitHubRepositoryCard
            key={repo.id}
            repository={repo}
            selected={selectedId === repo.id}
            onSelect={onSelect}
          />
        ))}

        {hasMore ? (
          <div className="flex justify-center pb-1">
            <Button
              type="button"
              variant="outline"
              disabled={loading}
              onClick={() => void load(page + 1, query, true)}
            >
              {loading ? "Loading…" : "Load more"}
            </Button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
