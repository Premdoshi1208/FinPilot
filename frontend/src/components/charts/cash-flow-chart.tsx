"use client";

import { LineChart as LineChartIcon } from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartEmpty } from "@/components/charts/chart-frame";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import { CHART_COLORS } from "@/components/charts/colors";
import { formatAxisCurrency, formatMonthLabel } from "@/lib/format";
import type { CashFlowPoint } from "@/lib/api";

export function CashFlowChart({ data }: { data: CashFlowPoint[] }) {
  if (data.length === 0) {
    return (
      <ChartEmpty
        icon={<LineChartIcon className="size-4 text-secondary" strokeWidth={1.75} />}
        title="No cash-flow history yet"
        description="Historical activity and a 30/60/90-day trajectory appear here after enough data exists."
      />
    );
  }

  const chartData = data.map((point) => ({
    date: point.date,
    Historical: point.forecast ? null : point.balance,
    Forecast: point.forecast ? point.balance : null,
  }));

  return (
    <div className="h-[22rem] w-full px-2 py-4">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={chartData} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
          <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={formatMonthLabel}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            minTickGap={28}
          />
          <YAxis
            tickFormatter={formatAxisCurrency}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={64}
          />
          <Tooltip
            content={<ChartTooltip labelFormatter={formatMonthLabel} valueFormatter={formatAxisCurrency} />}
          />
          <Area
            type="monotone"
            dataKey="Historical"
            name="Historical"
            stroke={CHART_COLORS.accent}
            fill={CHART_COLORS.accent}
            fillOpacity={0.08}
            strokeWidth={1.75}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="Forecast"
            name="Forecast"
            stroke={CHART_COLORS.info}
            strokeDasharray="4 4"
            dot={false}
            strokeWidth={1.75}
            connectNulls
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
