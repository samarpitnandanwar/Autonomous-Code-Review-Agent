"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { chartPalette } from "@/lib/constants/design-tokens";
import type { ReviewActivityPoint } from "@/types/analytics";

type LegacyActivityPoint = { date: string; reviews: number };

function normalize(
  data: Array<ReviewActivityPoint | LegacyActivityPoint>,
): ReviewActivityPoint[] {
  return data.map((item) => {
    if ("started" in item) return item;
    return {
      date: item.date,
      started: item.reviews,
      completed: 0,
      failed: 0,
    };
  });
}

export function ReviewActivityChart({
  data,
  loading = false,
}: {
  data: Array<ReviewActivityPoint | LegacyActivityPoint>;
  loading?: boolean;
}) {
  const chartData = normalize(data);
  const legacy = data.length > 0 && !("started" in data[0]);

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Review activity</CardTitle>
        <p className="text-xs text-muted">
          {legacy
            ? "Reviews created over the selected period"
            : "Reviews started, completed/partial, and failed"}
        </p>
      </CardHeader>
      <CardContent className="h-64">
        {loading ? <Skeleton className="h-full w-full" /> : null}
        {!loading && chartData.length === 0 ? (
          <EmptyState title="No review data available yet." />
        ) : null}
        {!loading && chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} accessibilityLayer>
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
              {legacy ? (
                <Bar dataKey="started" name="Reviews" fill={chartPalette.primary} radius={[4, 4, 0, 0]} />
              ) : (
                <>
                  <Bar dataKey="started" name="Started" fill={chartPalette.secondary} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="completed" name="Completed" fill={chartPalette.success} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="failed" name="Failed" fill={chartPalette.danger} radius={[4, 4, 0, 0]} />
                </>
              )}
            </BarChart>
          </ResponsiveContainer>
        ) : null}
      </CardContent>
    </Card>
  );
}
