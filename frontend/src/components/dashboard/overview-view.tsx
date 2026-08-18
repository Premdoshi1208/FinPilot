"use client";

import Link from "next/link";
import {
  Activity,
  Landmark,
  List,
  PiggyBank,
  ScanSearch,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { CashFlowChart } from "@/components/charts/cash-flow-chart";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { MetricCard } from "@/components/ui/metric-card";
import { MetricCardSkeleton } from "@/components/ui/skeleton";
import { StatusDot } from "@/components/ui/status-dot";
import { TransactionTable } from "@/components/transactions/transaction-table";
import { useDashboard } from "@/hooks/use-dashboard";
import { AGENT_CATALOG, EMPTY_METRIC, KPI_DEFINITIONS } from "@/lib/constants";
import { formatDate, formatMetric, formatPercent, formatScore } from "@/lib/format";
import { apiErrorCopy, type AgentLifecycleStatus, type DashboardSummary } from "@/lib/api";
import { HealthBreakdown } from "@/components/ui/health-breakdown";

const KPI_ICONS: Record<(typeof KPI_DEFINITIONS)[number]["icon"], LucideIcon> = {
  netWorth: Landmark,
  cash: Wallet,
  cashFlow: Activity,
  health: PiggyBank,
};

function metricFromSummary(
  summary: DashboardSummary | null,
  id: (typeof KPI_DEFINITIONS)[number]["id"],
) {
  const metric = summary?.[id];
  if (!metric || metric.value === null || metric.value === undefined) {
    return EMPTY_METRIC;
  }
  if (id === "financialHealth") {
    return formatScore(metric.value);
  }
  return formatMetric(metric.value, metric.currency);
}

function metricHint(
  summary: DashboardSummary | null,
  id: (typeof KPI_DEFINITIONS)[number]["id"],
) {
  const metric = summary?.[id];
  if (!metric || metric.value === null || metric.value === undefined) {
    if (id === "netWorth" || id === "cashAvailable") {
      return "Add account balances to calculate this metric.";
    }
    if (id === "financialHealth") return "Available after enough activity exists.";
    return "Available after data import.";
  }
  if (id === "financialHealth") {
    return metric.context ? `${metric.context} · explainable 0–100 score` : "Explainable 0–100 score";
  }
  if (id === "monthlyCashFlow") {
    if (summary?.savingsRate != null) {
      return `${formatPercent(summary.savingsRate)} savings rate this month`;
    }
    return metric.context ?? "Latest month with activity";
  }
  return metric.asOf ? `As of ${formatDate(metric.asOf)}` : "Calculated from imported activity";
}

export function OverviewView() {
  const { data, loading, error, refetch } = useDashboard();
  const cashFlow = data?.cashFlow ?? [];
  const recent = data?.recentTransactions ?? [];
  const insights = data?.insights ?? [];
  const hasForecast = cashFlow.some((point) => point.forecast);
  const relativeCashFlow = data?.cashAvailable.value == null && cashFlow.length > 0;

  if (error) {
    return (
      <>
        <PageHeader
          eyebrow="Financial Command Center"
          title="Overview"
          description="Financial intelligence across your accounts, cash flow, spending, risk, and AI recommendations."
        />
        <ErrorState
          title={apiErrorCopy(error).title}
          description={apiErrorCopy(error).description}
          onRetry={refetch}
          className="surface-card"
        />
      </>
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Financial Command Center"
        title="Overview"
        description="Financial intelligence across your accounts, cash flow, spending, risk, and AI recommendations."
      />

      <section
        aria-label="Key metrics"
        className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4"
      >
        {loading
          ? KPI_DEFINITIONS.map((item) => <MetricCardSkeleton key={item.id} />)
          : KPI_DEFINITIONS.map((item) => {
              const Icon = KPI_ICONS[item.icon];
              const missing =
                item.id === "netWorth" || item.id === "cashAvailable"
                  ? data?.[item.id]?.value == null
                  : false;
              return (
                <MetricCard
                  key={item.id}
                  label={item.label}
                  value={missing ? "Add balance" : metricFromSummary(data, item.id)}
                  hint={
                    item.id === "financialHealth" && (data?.healthBreakdown?.length ?? 0) > 0 ? (
                      <>
                        <p>{metricHint(data, item.id)}</p>
                        <HealthBreakdown
                          value={data?.financialHealth.value}
                          band={data?.financialHealth.context}
                          components={data?.healthBreakdown ?? []}
                        />
                      </>
                    ) : (
                      metricHint(data, item.id)
                    )
                  }
                  icon={<Icon className="size-4" strokeWidth={1.75} aria-hidden="true" />}
                  action={
                    missing ? (
                      <Link href="/data" className="text-[11px] font-medium text-accent hover:underline">
                        Add in Data Sources
                      </Link>
                    ) : undefined
                  }
                />
              );
            })}
      </section>

      <section
        aria-label="Analysis"
        className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.45fr)_minmax(20rem,1fr)]"
      >
        <Card className="flex min-h-[22rem] flex-col">
          <CardHeader
            title="Cash Flow"
            description={
              relativeCashFlow
                ? "Cumulative net cash flow. Add account balances to show funded position."
                : hasForecast
                  ? "Historical activity with a 30/60/90-day trajectory"
                  : "Historical cash movement from imported activity"
            }
          />
          <CashFlowChart data={cashFlow} />
        </Card>

        <Card className="flex min-h-[22rem] flex-col">
          <CardHeader
            title="AI Financial Intelligence"
            description="Findings from detectors and the latest agent run"
          />
          <div className="flex flex-1 flex-col px-5 py-6">
            {insights.length === 0 ? (
              <EmptyState
                className="flex-1 py-6"
                icon={<ScanSearch className="size-4 text-secondary" strokeWidth={1.75} />}
                title="No insights generated yet"
                description="Import activity, then run financial analysis from Agent Center."
                action={
                  <Link
                    href="/agents"
                    className="inline-flex h-9 items-center rounded-md bg-accent px-3.5 text-[13px] font-medium text-white hover:bg-accent-hover"
                  >
                    Open Agent Center
                  </Link>
                }
              />
            ) : (
              <ul className="flex-1 space-y-3">
                {insights.slice(0, 4).map((insight) => (
                  <li key={insight.id}>
                    <Link href="/insights" className="block rounded-md border border-border px-3 py-2 hover:bg-card-hover">
                      <p className="min-w-0 text-[13px] font-medium leading-snug break-words whitespace-normal [overflow-wrap:anywhere] line-clamp-2">
                        {insight.title}
                      </p>
                      <p className="mt-1 line-clamp-2 text-[12px] leading-relaxed text-secondary">{insight.description}</p>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <ul className="mt-3 flex flex-wrap justify-center gap-1.5">
              {AGENT_CATALOG.map((agent) => (
                <li key={agent.id}>
                  <Badge>{agent.name}</Badge>
                </li>
              ))}
            </ul>
          </div>
        </Card>
      </section>

      <section aria-label="Operations" className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="flex min-h-[16rem] flex-col">
          <CardHeader title="Recent Activity" />
          {recent.length === 0 ? (
            <EmptyState
              className="flex-1"
              icon={<List className="size-4 text-secondary" strokeWidth={1.75} />}
              title="No transactions imported"
              description="Account activity will appear here after a CSV import."
              action={
                <Link
                  href="/data"
                  className="inline-flex h-9 items-center rounded-md bg-accent px-3.5 text-[13px] font-medium text-white hover:bg-accent-hover"
                >
                  Import data
                </Link>
              }
            />
          ) : (
            <TransactionTable transactions={recent} />
          )}
        </Card>

        <Card className="flex min-h-[16rem] flex-col">
          <CardHeader title="Agent System" />
          <ul className="divide-y divide-border">
            {AGENT_CATALOG.map((agent) => {
              const live = data?.agents.find((item) => item.id === agent.id);
              return (
                <li
                  key={agent.id}
                  className="flex items-center justify-between gap-4 px-5 py-3.5"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <StatusDot tone={statusTone(live?.status)} />
                    <span className="truncate text-[13px] font-medium">{agent.name}</span>
                  </div>
                  <span className="shrink-0 text-[12px] capitalize text-muted">
                    {live?.status && live.status !== "waiting" && live.status !== "idle"
                      ? live.status.replace("_", " ")
                      : "Waiting"}
                  </span>
                </li>
              );
            })}
          </ul>
        </Card>
      </section>
    </>
  );
}

function statusTone(status?: AgentLifecycleStatus) {
  if (status === "failed") return "negative";
  if (status === "completed") return "positive";
  if (status === "running") return "ready";
  return "neutral";
}
