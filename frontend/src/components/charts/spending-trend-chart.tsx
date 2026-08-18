"use client";

import { TrendingUp } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartEmpty } from "@/components/charts/chart-frame";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import { CHART_COLORS } from "@/components/charts/colors";
import { formatAxisCurrency, formatDate } from "@/lib/format";
import type { SpendingTrendPoint } from "@/lib/api";

export function SpendingTrendChart({ data }: { data: SpendingTrendPoint[] }) {
  if (data.length === 0) {
    return (
      <ChartEmpty
        icon={<TrendingUp className="size-4 text-secondary" strokeWidth={1.75} />}
        title="No spending trend yet"
        description="Time-series spending will appear here after transactions are imported."
      />
    );
  }

  return (
    <div className="h-[18rem] w-full px-2 py-4">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={(value: string) => formatDate(value)}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            minTickGap={24}
          />
          <YAxis
            tickFormatter={formatAxisCurrency}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={64}
          />
          <Tooltip content={<ChartTooltip labelFormatter={formatDate} />} />
          <Line
            type="monotone"
            dataKey="amount"
            name="Spending"
            stroke={CHART_COLORS.accent}
            strokeWidth={1.75}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
