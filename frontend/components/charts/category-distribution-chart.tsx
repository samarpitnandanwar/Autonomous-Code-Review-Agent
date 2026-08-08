"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { chartPalette } from "@/lib/constants/design-tokens";
import type { NamedCount } from "@/types/analytics";

export function CategoryDistributionChart({
  data,
  loading = false,
}: {
  data: NamedCount[];
  loading?: boolean;
}) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Category distribution</CardTitle>
        <p className="text-xs text-muted">Finding counts by category</p>
      </CardHeader>
      <CardContent className="h-64">
        {loading ? <Skeleton className="h-full w-full" /> : null}
        {!loading && data.length === 0 ? (
          <EmptyState title="No findings detected in the selected period." />
        ) : null}
        {!loading && data.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" accessibilityLayer>
              <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
              <XAxis type="number" allowDecimals={false} stroke={chartPalette.muted} fontSize={12} />
              <YAxis
                type="category"
                dataKey="name"
                width={110}
                stroke={chartPalette.muted}
                fontSize={12}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: "#111827",
                  border: "1px solid #263247",
                  borderRadius: 8,
                  color: "#F8FAFC",
                }}
              />
              <Bar dataKey="value" name="Findings" fill={chartPalette.primary} radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        ) : null}
      </CardContent>
    </Card>
  );
}
