"use client";

import { useState } from "react";

import { StatusBadge } from "@/components/ui/status-badge";
import { Pagination } from "@/components/ui/pagination";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ReviewSummary } from "@/lib/mock-data/types";
import { formatRelativeTime } from "@/lib/utils";

const reviewStatusTone = {
  queued: "muted",
  running: "warning",
  completed: "success",
  failed: "danger",
  cancelled: "muted",
} as const;

export function RecentReviewsTable({ reviews }: { reviews: ReviewSummary[] }) {
  const [page, setPage] = useState(1);
  const pageCount = 4;

  return (
    <Card className="xl:col-span-2">
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle>Recent reviews</CardTitle>
          <p className="text-xs text-muted">Latest analysis runs</p>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Project</TableHead>
              <TableHead>Branch</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Quality</TableHead>
              <TableHead>Findings</TableHead>
              <TableHead>When</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {reviews.map((review) => (
              <TableRow key={review.id}>
                <TableCell className="font-medium text-text">
                  {review.projectName}
                </TableCell>
                <TableCell className="font-mono text-xs text-muted">
                  {review.branch}
                </TableCell>
                <TableCell>
                  <StatusBadge
                    label={review.status}
                    tone={reviewStatusTone[review.status]}
                  />
                </TableCell>
                <TableCell>
                  {review.qualityScore?.toFixed(1) ?? "—"}
                </TableCell>
                <TableCell>
                  {review.findingsCount}
                  {review.criticalCount > 0
                    ? ` · ${review.criticalCount} critical`
                    : ""}
                </TableCell>
                <TableCell className="text-muted">
                  {formatRelativeTime(review.createdAt)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <Pagination page={page} pageCount={pageCount} onPageChange={setPage} />
      </CardContent>
    </Card>
  );
}
