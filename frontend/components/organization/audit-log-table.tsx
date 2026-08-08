import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { formatRelativeTime } from "@/lib/utils";
import type { AuditEvent } from "@/types/organization";
import { Activity } from "lucide-react";

export interface AuditLogTableProps {
  events: AuditEvent[];
  loading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
}

export function AuditLogTable({
  events,
  loading = false,
  emptyTitle = "No activity yet",
  emptyDescription = "Organization actions will appear here.",
}: AuditLogTableProps) {
  if (loading) {
    return (
      <div className="space-y-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <EmptyState
        icon={Activity}
        title={emptyTitle}
        description={emptyDescription}
      />
    );
  }

  return (
    <div className="rounded-md border border-border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Action</TableHead>
            <TableHead>Actor</TableHead>
            <TableHead>When</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {events.map((event) => (
            <TableRow key={event.id}>
              <TableCell className="font-medium text-text">
                {event.action.replace(/_/g, " ")}
              </TableCell>
              <TableCell className="text-muted">
                {event.actor_name ?? "System"}
              </TableCell>
              <TableCell className="text-muted">
                {formatRelativeTime(event.created_at)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
