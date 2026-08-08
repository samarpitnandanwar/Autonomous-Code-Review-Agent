"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { StatusBadge } from "@/components/ui/status-badge";
import { EmptyState } from "@/components/ui/empty-state";
import { formatRelativeTime } from "@/lib/utils";
import type { ProjectComparisonItem } from "@/types/analytics";

type SortKey =
  | "project_name"
  | "quality_score"
  | "security_score"
  | "reviews_count"
  | "critical_count"
  | "high_count"
  | "last_review_at";

const healthTone = {
  healthy: "success",
  warning: "warning",
  critical: "danger",
  no_data: "muted",
} as const;

export function ProjectComparisonTable({
  items,
}: {
  items: ProjectComparisonItem[];
}) {
  const [sortKey, setSortKey] = useState<SortKey>("quality_score");
  const [asc, setAsc] = useState(false);

  const sorted = useMemo(() => {
    const copy = [...items];
    copy.sort((a, b) => {
      const left = a[sortKey];
      const right = b[sortKey];
      if (left == null && right == null) return 0;
      if (left == null) return 1;
      if (right == null) return -1;
      if (typeof left === "string" && typeof right === "string") {
        return asc ? left.localeCompare(right) : right.localeCompare(left);
      }
      return asc
        ? Number(left) - Number(right)
        : Number(right) - Number(left);
    });
    return copy;
  }, [items, sortKey, asc]);

  function onSort(key: SortKey) {
    if (sortKey === key) {
      setAsc((value) => !value);
      return;
    }
    setSortKey(key);
    setAsc(false);
  }

  if (items.length === 0) {
    return <EmptyState title="No projects available." />;
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>
              <button type="button" onClick={() => onSort("project_name")}>
                Project
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("quality_score")}>
                Quality
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("security_score")}>
                Security
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("reviews_count")}>
                Reviews
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("critical_count")}>
                Critical
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("high_count")}>
                High
              </button>
            </TableHead>
            <TableHead>
              <button type="button" onClick={() => onSort("last_review_at")}>
                Last Review
              </button>
            </TableHead>
            <TableHead>Health</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {sorted.map((item) => (
            <TableRow key={item.project_id}>
              <TableCell>
                <Link
                  href={`/projects/${item.project_id}/analytics`}
                  className="font-medium text-primary hover:underline"
                >
                  {item.project_name}
                </Link>
              </TableCell>
              <TableCell>{item.quality_score?.toFixed(1) ?? "—"}</TableCell>
              <TableCell>{item.security_score?.toFixed(1) ?? "—"}</TableCell>
              <TableCell>{item.reviews_count}</TableCell>
              <TableCell className="text-danger">{item.critical_count}</TableCell>
              <TableCell>{item.high_count}</TableCell>
              <TableCell>
                {item.last_review_at
                  ? formatRelativeTime(item.last_review_at)
                  : "—"}
              </TableCell>
              <TableCell>
                <StatusBadge
                  label={item.health.replace("_", " ")}
                  tone={
                    healthTone[item.health as keyof typeof healthTone] ?? "muted"
                  }
                />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
