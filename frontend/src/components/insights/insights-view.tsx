"use client";

import { useMemo, useState } from "react";
import { ScanSearch } from "lucide-react";
import { PageHeader } from "@/components/layout/page-header";
import { EmptyState } from "@/components/ui/empty-state";
import { InsightSkeleton } from "@/components/ui/skeleton";
import { Tabs } from "@/components/ui/tabs";
import { InsightCard } from "@/components/insights/insight-card";
import { useInsights } from "@/hooks/use-insights";
import { INSIGHT_FILTERS } from "@/lib/constants";
import { apiErrorCopy, type FinancialInsight } from "@/lib/api";
import { ErrorState } from "@/components/ui/error-state";

export function InsightsView() {
  const { data, loading, error, refetch } = useInsights();
  const [filter, setFilter] = useState<(typeof INSIGHT_FILTERS)[number]["id"]>("all");

  const visible = useMemo(() => {
    const insights = data ?? [];
    return insights.filter((insight) => matchesFilter(insight, filter));
  }, [data, filter]);

  return (
    <>
      <PageHeader
        title="AI Financial Intelligence"
        description="Prioritized findings generated from your financial activity and behavioral patterns."
      />

      <Tabs
        value={filter}
        onChange={(value) => setFilter(value as (typeof INSIGHT_FILTERS)[number]["id"])}
        items={INSIGHT_FILTERS}
      />

      {error ? (
        <ErrorState
          title={apiErrorCopy(error).title}
          description={apiErrorCopy(error).description}
          onRetry={refetch}
          className="surface-card"
        />
      ) : loading ? (
        <div className="grid grid-cols-1 gap-3">
          <InsightSkeleton />
          <InsightSkeleton />
        </div>
      ) : visible.length === 0 ? (
        <EmptyState
          className="surface-card py-16"
          icon={<ScanSearch className="size-4 text-secondary" strokeWidth={1.75} />}
          title="No insights generated yet"
          description="Once financial data is connected, FinPilot's agents will detect anomalies, recurring costs, cash-flow risks, and financial opportunities."
        />
      ) : (
        <div className="grid grid-cols-1 gap-3">
          {visible.map((insight) => (
            <InsightCard key={insight.id} insight={insight} />
          ))}
        </div>
      )}
    </>
  );
}

function matchesFilter(
  insight: FinancialInsight,
  filter: (typeof INSIGHT_FILTERS)[number]["id"],
): boolean {
  if (filter === "all") return true;
  if (filter === "critical") return insight.severity === "critical";
  if (filter === "opportunities") return insight.severity === "opportunity";
  if (filter === "anomalies") return insight.severity === "anomaly";
  if (filter === "subscriptions") return insight.category === "subscriptions";
  if (filter === "recurring") return insight.category === "recurring";
  if (filter === "cash_flow") return insight.category === "cash_flow";
  return true;
}
