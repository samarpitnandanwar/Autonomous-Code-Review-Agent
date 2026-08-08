"use client";

import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import type { NamedCount } from "@/types/analytics";

export function SeverityDistributionChart({
  data,
  loading = false,
  title = "Severity distribution",
}: {
  data: NamedCount[];
  loading?: boolean;
  title?: string;
}) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <p className="text-xs text-muted">Finding counts by severity</p>
      </CardHeader>
      <CardContent className="h-64">
        {loading ? <Skeleton className="h-full w-full" /> : null}
        {!loading && data.length === 0 ? (
          <EmptyState title="No findings detected in the selected period." />
        ) : null}
        {!loading && data.length > 0 ? (
          <div className="grid h-full grid-cols-[1fr_auto] gap-3">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart accessibilityLayer>
                <Pie data={data} dataKey="value" nameKey="name" innerRadius={45} outerRadius={80}>
                  {data.map((item) => (
                    <Cell key={item.name} fill={item.color || "#60A5FA"} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "#111827",
                    border: "1px solid #263247",
                    borderRadius: 8,
                    color: "#F8FAFC",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
            <ul className="space-y-2 self-center text-xs text-muted">
              {data.map((item) => (
                <li key={item.name} className="flex items-center gap-2">
                  <span
                    className="inline-block size-2.5 rounded-full"
                    style={{ background: item.color || "#60A5FA" }}
                  />
                  <span className="text-text">{item.name}</span>
                  <span className="font-mono">{item.value}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
