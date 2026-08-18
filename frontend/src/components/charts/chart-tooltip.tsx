"use client";

import { formatAxisCurrency } from "@/lib/format";

type TooltipItem = {
  dataKey?: string | number;
  name?: string;
  value?: unknown;
  color?: string;
};

export function ChartTooltip({
  active,
  payload,
  label,
  labelFormatter,
  valueFormatter = formatAxisCurrency,
}: {
  active?: boolean;
  payload?: ReadonlyArray<TooltipItem>;
  label?: unknown;
  labelFormatter?: (value: string) => string;
  valueFormatter?: (value: number) => string;
}) {
  if (!active || !payload?.length) return null;
  const rawLabel = label == null ? "" : String(label);
  const displayLabel = labelFormatter ? labelFormatter(rawLabel) : rawLabel;

  return (
    <div className="rounded-md border border-border bg-chart-tooltip px-3 py-2 shadow-sm">
      {displayLabel ? (
        <p className="text-[11px] font-medium text-muted">{displayLabel}</p>
      ) : null}
      <ul className="mt-1 space-y-0.5">
        {payload
          .filter((entry) => entry.value !== null && entry.value !== undefined)
          .map((entry) => {
            const numeric = typeof entry.value === "number" ? entry.value : Number(entry.value);
            return (
              <li
                key={String(entry.dataKey ?? entry.name)}
                className="flex items-center gap-2 text-[12px] text-foreground"
              >
                <span
                  className="size-1.5 rounded-full"
                  style={{ backgroundColor: String(entry.color ?? "var(--accent)") }}
                  aria-hidden="true"
                />
                <span className="text-secondary">{String(entry.name)}:</span>
                <span className="tabular font-medium">
                  {Number.isFinite(numeric) ? valueFormatter(numeric) : String(entry.value ?? "—")}
                </span>
              </li>
            );
          })}
      </ul>
    </div>
  );
}
