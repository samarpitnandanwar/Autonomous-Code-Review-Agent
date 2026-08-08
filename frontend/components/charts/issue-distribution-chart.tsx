"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { IssueDistributionItem } from "@/lib/mock-data/types";

export function IssueDistributionChart({
  data,
}: {
  data: IssueDistributionItem[];
}) {
  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Issue distribution</CardTitle>
        <p className="text-xs text-muted">Findings by category</p>
      </CardHeader>
      <CardContent className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius={55}
              outerRadius={85}
              paddingAngle={3}
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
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
        <ul className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted">
          {data.map((item) => (
            <li key={item.name} className="flex items-center gap-2">
              <span
                className="size-2 rounded-full"
                style={{ background: item.color }}
                aria-hidden
              />
              {item.name} · {item.value}
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
