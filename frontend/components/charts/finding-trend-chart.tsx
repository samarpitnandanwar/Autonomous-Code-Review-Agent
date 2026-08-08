"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { chartPalette } from "@/lib/constants/design-tokens";
import { cn } from "@/lib/utils";
import type { FindingTrendPoint } from "@/types/analytics";

const SERIES = [
  { key: "critical", label: "Critical", color: chartPalette.danger },
  { key: "high", label: "High", color: "#F97316" },
  { key: "medium", label: "Medium", color: chartPalette.warning },
  { key: "low", label: "Low", color: chartPalette.primary },
  { key: "info", label: "Info", color: chartPalette.muted },
] as const;

export function FindingTrendChart({
  data,
  loading = false,
}: {
  data: FindingTrendPoint[];
  loading?: boolean;
}) {
  const [enabled, setEnabled] = useState<Record<string, boolean>>({
    critical: true,
    high: true,
    medium: true,
    low: true,
    info: false,
  });

  const visible = useMemo(
    () => SERIES.filter((item) => enabled[item.key]),
    [enabled],
  );

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Finding trend</CardTitle>
        <p className="text-xs text-muted">Severity counts from completed reviews</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {SERIES.map((item) => (
            <button
              key={item.key}
              type="button"
              className={cn(
                "rounded-md border px-2 py-1 text-[11px]",
                enabled[item.key]
                  ? "border-primary/40 text-text"
                  : "border-border text-muted",
              )}
              onClick={() =>
                setEnabled((current) => ({
                  ...current,
                  [item.key]: !current[item.key],
                }))
              }
            >
              {item.label}
            </button>
          ))}
        </div>
      </CardHeader>
      <CardContent className="h-64">
        {loading ? <Skeleton className="h-full w-full" /> : null}
        {!loading && data.length === 0 ? (
          <EmptyState title="No findings detected in the selected period." />
        ) : null}
        {!loading && data.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} accessibilityLayer>
              <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
              <XAxis dataKey="date" stroke={chartPalette.muted} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis allowDecimals={false} stroke={chartPalette.muted} fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{
                  background: "#111827",
                  border: "1px solid #263247",
                  borderRadius: 8,
                  color: "#F8FAFC",
                }}
              />
              <Legend />
              {visible.map((item) => (
                <Line
                  key={item.key}
                  type="monotone"
                  dataKey={item.key}
                  name={item.label}
                  stroke={item.color}
                  strokeWidth={2}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        ) : null}
      </CardContent>
    </Card>
  );
}
