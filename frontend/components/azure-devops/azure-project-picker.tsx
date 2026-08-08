"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/config";
import { formatRelativeTime } from "@/lib/utils";
import { azureDevOpsService } from "@/services/azure-devops";
import type { AzureProject } from "@/types/azure-devops";

interface AzureProjectPickerProps {
  organization: string;
  selectedId?: string | null;
  onSelect: (project: AzureProject) => void;
}

export function AzureProjectPicker({
  organization,
  selectedId,
  onSelect,
}: AzureProjectPickerProps) {
  const [items, setItems] = useState<AzureProject[]>([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [skip, setSkip] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load(nextSkip: number, nextQuery: string, append = false) {
    setLoading(true);
    setError(null);
    try {
      const result = await azureDevOpsService.getProjects(organization, {
        top: 30,
        skip: nextSkip,
        search: nextQuery || undefined,
      });
      setItems((current) =>
        append ? [...current, ...result.items] : result.items,
      );
      setSkip(nextSkip);
      setHasMore(result.has_more);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load Azure DevOps projects.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!organization) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load(0, "");
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [organization]);

  if (!organization) {
    return <p className="text-sm text-muted">Select an organization first.</p>;
  }

  return (
    <div className="space-y-4">
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          setQuery(search.trim());
          void load(0, search.trim());
        }}
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
          <Input
            className="pl-9"
            placeholder="Search projects"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search Azure projects"
          />
        </div>
        <Button type="submit" variant="outline">
          Search
        </Button>
      </form>

      {error ? (
        <ErrorState
          title="Unable to load projects"
          message={error}
          onRetry={() => void load(skip, query)}
        />
      ) : null}

      {!error && loading && items.length === 0 ? (
        <Skeleton className="h-24 w-full" />
      ) : null}

      {!error && !loading && items.length === 0 ? (
        <EmptyState
          title="No projects found"
          description="Try another search or organization."
        />
      ) : null}

      <div className="space-y-2">
        {items.map((project) => (
          <button
            key={project.id}
            type="button"
            className={`w-full rounded-lg border px-4 py-3 text-left transition ${
              selectedId === project.id
                ? "border-accent bg-accent/5"
                : "border-border hover:border-accent/40"
            }`}
            onClick={() => onSelect(project)}
          >
            <p className="font-medium text-text">{project.name}</p>
            <p className="mt-1 line-clamp-2 text-sm text-muted">
              {project.description || "No description"}
            </p>
            <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted">
              {project.visibility ? <span>{project.visibility}</span> : null}
              {project.last_update_time ? (
                <span>Updated {formatRelativeTime(project.last_update_time)}</span>
              ) : null}
            </div>
          </button>
        ))}
      </div>

      {hasMore ? (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            disabled={loading}
            onClick={() => void load(skip + 30, query, true)}
          >
            {loading ? "Loading…" : "Load more"}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
