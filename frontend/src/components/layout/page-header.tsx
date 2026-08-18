"use client";

import { StatusDot } from "@/components/ui/status-dot";
import { useDataStatusContext } from "@/components/providers/data-status-provider";

export function PageHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow?: string;
  title: string;
  description: string;
}) {
  const { error, data } = useDataStatusContext();
  const awaitingData = !data?.connected;

  return (
    <header className="flex flex-col gap-5 border-b border-border pb-5 sm:flex-row sm:items-start sm:justify-between lg:pb-6">
      <div className="max-w-2xl">
        {eyebrow ? (
          <p className="text-[11px] font-medium uppercase tracking-[0.16em] text-muted">
            {eyebrow}
          </p>
        ) : null}
        <h1
          className={`text-[1.75rem] font-semibold leading-none tracking-tight text-foreground ${eyebrow ? "mt-2" : ""}`}
        >
          {title}
        </h1>
        <p className="mt-3 max-w-xl text-[13px] leading-relaxed text-secondary">
          {description}
        </p>
      </div>

      <dl className="surface-card flex shrink-0 flex-col gap-2.5 px-4 py-3 sm:min-w-[220px]">
        <div className="flex items-center gap-2.5">
          <StatusDot tone="ready" />
          <div>
            <dt className="sr-only">Application status</dt>
            <dd className="text-[13px] font-medium text-foreground">System ready</dd>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          <StatusDot tone={error ? "warning" : awaitingData ? "neutral" : "positive"} />
          <div>
            <dt className="sr-only">Data status</dt>
            <dd className="text-[13px] text-secondary">
              {error
                ? error.isUnreachable
                  ? "FinPilot API unavailable"
                  : "FinPilot API error"
                : awaitingData
                  ? "Awaiting financial data"
                  : "Financial data connected"}
            </dd>
          </div>
        </div>
      </dl>
    </header>
  );
}
