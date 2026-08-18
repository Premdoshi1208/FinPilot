import { cn } from "@/lib/cn";
import { EMPTY_METRIC } from "@/lib/constants";
import type { ReactNode } from "react";

export function MetricCard({
  label,
  value = EMPTY_METRIC,
  hint = "Available after data import",
  icon,
  action,
  className,
}: {
  label: string;
  value?: string;
  hint?: ReactNode;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const missing = value === EMPTY_METRIC;

  return (
    <article className={cn("surface-card px-4 py-4 lg:px-5", className)}>
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[12px] font-medium tracking-wide text-secondary">
          {label}
        </h2>
        {icon ? (
          <span className="flex size-8 items-center justify-center rounded-md border border-border bg-elevated text-secondary">
            {icon}
          </span>
        ) : null}
      </div>
      <p className={`mt-3 font-mono text-[1.5rem] font-medium leading-none tracking-tight tabular ${missing ? "text-secondary" : "text-foreground"}`}>
        {value}
      </p>
      {hint ? <div className="mt-2.5 text-[11px] leading-relaxed text-muted">{hint}</div> : null}
      {action ? <div className="mt-3">{action}</div> : null}
    </article>
  );
}
