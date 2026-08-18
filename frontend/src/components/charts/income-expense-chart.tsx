"use client";

import { BarChart3 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartEmpty } from "@/components/charts/chart-frame";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import { CHART_COLORS } from "@/components/charts/colors";
import { formatAxisCurrency, formatMonthLabel } from "@/lib/format";
import type { MonthlyFlow } from "@/lib/api";

export function IncomeExpenseChart({ data }: { data: MonthlyFlow[] }) {
  if (data.length === 0) {
    return (
      <ChartEmpty
        icon={<BarChart3 className="size-4 text-secondary" strokeWidth={1.75} />}
        title="No cash-flow data"
        description="Income and expenses will appear here after financial activity is imported."
      />
    );
  }

  return (
    <div className="h-[20rem] w-full px-2 py-4">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} />
          <XAxis
            dataKey="period"
            tickFormatter={formatMonthLabel}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            tickFormatter={formatAxisCurrency}
            tick={{ fill: CHART_COLORS.muted, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={64}
          />
          <Tooltip content={<ChartTooltip labelFormatter={formatMonthLabel} />} />
          <Bar dataKey="income" name="Income" fill={CHART_COLORS.positive} radius={[4, 4, 0, 0]} />
          <Bar dataKey="expenses" name="Expenses" fill={CHART_COLORS.negative} radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
