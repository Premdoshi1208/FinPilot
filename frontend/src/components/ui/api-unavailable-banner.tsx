"use client";

import { Button } from "@/components/ui/button";
import { useDataStatusContext } from "@/components/providers/data-status-provider";

export function ApiUnavailableBanner() {
  const { error, refetch, apiUnavailable } = useDataStatusContext();

  if (!error) return null;

  const unreachable = apiUnavailable;
  const title = unreachable
    ? "Unable to reach FinPilot API. "
    : "FinPilot API returned an error. ";
  const detail = unreachable
    ? "The financial intelligence service is currently unavailable."
    : error.message;

  return (
    <div
      className="flex items-center justify-between gap-3 border-b border-border bg-info-muted px-4 py-2.5 sm:px-6 lg:px-8"
      role="status"
    >
      <p className="text-[12px] text-secondary">
        <span className="font-medium text-foreground">{title}</span>
        {detail}
      </p>
      <Button size="sm" onClick={refetch}>
        Retry
      </Button>
    </div>
  );
}
