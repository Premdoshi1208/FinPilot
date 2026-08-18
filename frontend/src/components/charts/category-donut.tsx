"use client";

import { PieChart as PieIcon } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { ChartEmpty } from "@/components/charts/chart-frame";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import { CHART_COLORS } from "@/components/charts/colors";
import { Amount } from "@/components/ui/amount";
import type { SpendingCategory } from "@/lib/api";

export function CategoryDonut({ data }: { data: SpendingCategory[] }) {
  if (data.length === 0) {
    return (
      <ChartEmpty
        icon={<PieIcon className="size-4 text-secondary" strokeWidth={1.75} />}
        title="No spending data"
        description="Category distribution will appear here after transactions are imported."
      />
    );
  }

  return (
    <div className="grid gap-4 p-4 md:grid-cols-[minmax(0,1fr)_12rem]">
      <div className="h-[16rem]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="amount"
              nameKey="category"
              innerRadius={58}
              outerRadius={84}
              paddingAngle={2}
            >
              {data.map((entry, index) => (
                <Cell
                  key={entry.category}
                  fill={CHART_COLORS.series[index % CHART_COLORS.series.length]}
                />
              ))}
            </Pie>
            <Tooltip content={<ChartTooltip />} />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="flex flex-col justify-center gap-2">
        {data.map((entry, index) => (
          <li key={entry.category} className="flex items-center justify-between gap-3 text-[12px]">
            <span className="flex items-center gap-2 text-secondary">
              <span
                className="size-1.5 rounded-full"
                style={{ backgroundColor: CHART_COLORS.series[index % CHART_COLORS.series.length] }}
                aria-hidden="true"
              />
              {entry.category}
            </span>
            <Amount value={entry.amount} signed={false} />
          </li>
        ))}
      </ul>
    </div>
  );
}
