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
import { chartPalette } from "@/lib/constants/design-tokens";
import type { ReviewActivityPoint } from "@/lib/mock-data/types";

export function ReviewActivityChart({ data }: { data: ReviewActivityPoint[] }) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Review activity</CardTitle>
        <p className="text-xs text-muted">Reviews started this week</p>
      </CardHeader>
      <CardContent className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
            <XAxis
              dataKey="date"
              stroke={chartPalette.muted}
              fontSize={12}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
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
            <Bar
              dataKey="reviews"
              fill={chartPalette.primary}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
