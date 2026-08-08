"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { chartPalette } from "@/lib/constants/design-tokens";
import type { LanguageDistributionItem } from "@/lib/mock-data/types";

export function LanguageDistributionChart({
  data,
}: {
  data: LanguageDistributionItem[];
}) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Language distribution</CardTitle>
        <p className="text-xs text-muted">Share of scanned repositories</p>
      </CardHeader>
      <CardContent className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ left: 16 }}>
            <CartesianGrid stroke={chartPalette.muted} strokeOpacity={0.15} />
            <XAxis type="number" hide />
            <YAxis
              type="category"
              dataKey="name"
              width={90}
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
            <Bar dataKey="value" radius={[0, 4, 4, 0]}>
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
