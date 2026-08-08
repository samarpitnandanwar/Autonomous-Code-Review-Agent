"use client";

import {
  CartesianGrid,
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
import type { QualityTrendPoint } from "@/types/analytics";

export function QualityTrendChart({
  data,
  title = "Quality trend",
  description = "Average quality score from completed and partial reviews",
  loading = false,
}: {
  data: QualityTrendPoint[];
  title?: string;
  description?: string;
  loading?: boolean;
}) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <p className="text-xs text-muted">{description}</p>
      </CardHeader>
      <CardContent className="h-64">
        {loading ? <Skeleton className="h-full w-full" /> : null}
        {!loading && data.length === 0 ? (
          <EmptyState
            title="No review data available yet."
            description="Completed reviews will appear here."
          />
        ) : null}
        {!loading && data.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} accessibilityLayer>
              <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
              <XAxis dataKey="date" stroke={chartPalette.muted} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis domain={[0, 10]} stroke={chartPalette.muted} fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{
                  background: "#111827",
                  border: "1px solid #263247",
                  borderRadius: 8,
                  color: "#F8FAFC",
                }}
              />
              <Line
                type="monotone"
                dataKey="score"
                name="Quality"
                stroke={chartPalette.primary}
                strokeWidth={2}
                dot={{ r: 3, fill: chartPalette.primary }}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : null}
      </CardContent>
    </Card>
  );
}
