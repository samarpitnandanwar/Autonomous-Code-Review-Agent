"use client";

import { SearchInput } from "@/components/ui/search-input";
import {
  filterFindings,
  type FindingFiltersState,
} from "@/lib/review-ui";
import { cn } from "@/lib/utils";
import type { FindingSeverity, FindingSource } from "@/types/platform";

export type { FindingFiltersState };
export { filterFindings };

export interface FindingFiltersProps {
  value: FindingFiltersState;
  categories: string[];
  files: string[];
  onChange: (next: FindingFiltersState) => void;
  className?: string;
}

export function FindingFilters({
  value,
  categories,
  files,
  onChange,
  className,
}: FindingFiltersProps) {
  return (
    <div className={cn("grid gap-3 lg:grid-cols-[1fr_repeat(4,minmax(0,9rem))]", className)}>
      <SearchInput
        value={value.query}
        placeholder="Search title, description, file, rule…"
        onChange={(event) =>
          onChange({ ...value, query: event.target.value })
        }
        aria-label="Search findings"
      />
      <select
        className="h-10 rounded-md border border-border bg-surface px-3 text-sm text-text"
        value={value.severity ?? ""}
        onChange={(event) =>
          onChange({
            ...value,
            severity: (event.target.value || null) as FindingSeverity | null,
          })
        }
        aria-label="Filter by severity"
      >
        <option value="">Severity</option>
        {(["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"] as FindingSeverity[]).map(
          (item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ),
        )}
      </select>
      <select
        className="h-10 rounded-md border border-border bg-surface px-3 text-sm text-text"
        value={value.category ?? ""}
        onChange={(event) =>
          onChange({ ...value, category: event.target.value || null })
        }
        aria-label="Filter by category"
      >
        <option value="">Category</option>
        {categories.map((item) => (
          <option key={item} value={item}>
            {item}
          </option>
        ))}
      </select>
      <select
        className="h-10 rounded-md border border-border bg-surface px-3 text-sm text-text"
        value={value.source ?? ""}
        onChange={(event) =>
          onChange({
            ...value,
            source: (event.target.value || null) as FindingSource | null,
          })
        }
        aria-label="Filter by source"
      >
        <option value="">Source</option>
        <option value="STATIC_ANALYZER">Static Analyzer</option>
        <option value="AI_AGENT">AI Agent</option>
      </select>
      <select
        className="h-10 rounded-md border border-border bg-surface px-3 text-sm text-text"
        value={value.file ?? ""}
        onChange={(event) =>
          onChange({ ...value, file: event.target.value || null })
        }
        aria-label="Filter by file"
      >
        <option value="">File</option>
        {files.map((item) => (
          <option key={item} value={item}>
            {item}
          </option>
        ))}
      </select>
    </div>
  );
}
