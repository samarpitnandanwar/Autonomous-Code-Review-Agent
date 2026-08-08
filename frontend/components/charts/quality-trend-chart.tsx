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
import { chartPalette } from "@/lib/constants/design-tokens";
import type { QualityTrendPoint } from "@/lib/mock-data/types";

export function QualityTrendChart({ data }: { data: QualityTrendPoint[] }) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Quality trend</CardTitle>
        <p className="text-xs text-muted">Average score over the last 7 days</p>
      </CardHeader>
      <CardContent className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
            <XAxis
              dataKey="date"
              stroke={chartPalette.muted}
              fontSize={12}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              domain={[0, 10]}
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
            <Line
              type="monotone"
              dataKey="score"
              stroke={chartPalette.primary}
              strokeWidth={2}
              dot={{ r: 3, fill: chartPalette.primary }}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
