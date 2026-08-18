"use client";

import { CategoryDonut } from "@/components/charts/category-donut";
import { IncomeExpenseChart } from "@/components/charts/income-expense-chart";
import { SpendingTrendChart } from "@/components/charts/spending-trend-chart";
import { PageHeader } from "@/components/layout/page-header";
import { Amount } from "@/components/ui/amount";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { MetricCard } from "@/components/ui/metric-card";
import { ChartSkeleton, MetricCardSkeleton } from "@/components/ui/skeleton";
import { useAnalytics } from "@/hooks/use-analytics";
import { EMPTY_METRIC, RATIO_DEFINITIONS } from "@/lib/constants";
import { formatMoney, formatPercent } from "@/lib/format";
import { apiErrorCopy, type FinancialRatios } from "@/lib/api";

export function AnalyticsView() {
  const { data, loading, error, refetch } = useAnalytics();
  const categories = data?.spendingByCategory ?? [];
  const flows = data?.incomeVsExpenses ?? [];
  const trend = data?.spendingTrend ?? [];
  const breakdown = data?.categoryBreakdown ?? [];
  const ratios = data?.ratios;

  if (error) {
    return (
      <>
        <PageHeader
          title="Financial Analytics"
          description="Understand how money moves across your financial life."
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
        title="Financial Analytics"
        description="Understand how money moves across your financial life."
      />

      <section className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Card className="flex min-h-[22rem] flex-col">
          <CardHeader title="Spending by Category" description="Share of spend by category" />
          {loading ? <ChartSkeleton /> : <CategoryDonut data={categories} />}
        </Card>
        <Card className="flex min-h-[22rem] flex-col">
          <CardHeader
            title="Income vs Expenses"
            description="Latest consecutive months with activity"
          />
          {loading ? <ChartSkeleton /> : <IncomeExpenseChart data={flows} />}
        </Card>
      </section>

      <Card className="flex min-h-[20rem] flex-col">
        <CardHeader title="Spending Trend" description="Prepared for time-series analysis" />
        {loading ? <ChartSkeleton /> : <SpendingTrendChart data={trend} />}
      </Card>

      <Card>
        <CardHeader title="Category Breakdown" description="This month versus previous month" />
        {loading ? (
          <ChartSkeleton className="min-h-[8rem]" />
        ) : breakdown.length === 0 ? (
          <EmptyState
            title="No category activity"
            description="A category comparison table will populate after transactions are imported."
            className="py-12"
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-[640px] w-full text-left">
              <thead className="border-b border-border bg-elevated">
                <tr>
                  {["Category", "This Month", "Previous Month", "Change", "Share"].map(
                    (column) => (
                      <th
                        key={column}
                        className="px-5 py-3 text-[11px] font-medium uppercase tracking-[0.08em] text-muted"
                      >
                        {column}
                      </th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {breakdown.map((row) => (
                  <tr key={row.category} className="border-b border-border last:border-b-0">
                    <td className="px-5 py-3 text-[13px] font-medium">{row.category}</td>
                    <td className="px-5 py-3">
                      <Amount value={row.thisMonth} signed={false} />
                    </td>
                    <td className="px-5 py-3">
                      <Amount value={row.previousMonth} signed={false} />
                    </td>
                    <td className="px-5 py-3">
                      <Amount value={row.change} />
                    </td>
                    <td className="px-5 py-3 tabular text-[13px] text-secondary">
                      {formatPercent(row.share)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <section aria-label="Financial ratios" className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {loading
          ? [...RATIO_DEFINITIONS, { id: "subscriptions" }].map((item) => (
              <MetricCardSkeleton key={item.id} />
            ))
          : (
            <>
              {RATIO_DEFINITIONS.map((item) => (
                <MetricCard
                  key={item.id}
                  label={item.label}
                  value={ratioValue(ratios, item.id)}
                  hint={ratioHint(ratios, item.id)}
                />
              ))}
              <MetricCard
                label="Subscriptions"
                value={
                  ratios?.subscriptionMonthly == null
                    ? EMPTY_METRIC
                    : formatMoney(ratios.subscriptionMonthly)
                }
                hint={
                  ratios?.subscriptionRatio == null
                    ? "Digital and service memberships only — not rent or utilities."
                    : `${formatPercent(ratios.subscriptionRatio)} of monthly expenses`
                }
              />
            </>
          )}
      </section>
    </>
  );
}

function ratioValue(
  ratios: FinancialRatios | undefined,
  id: keyof FinancialRatios,
): string {
  if (!ratios) return EMPTY_METRIC;
  const value = ratios[id];
  if (typeof value !== "number") return EMPTY_METRIC;
  if (id === "recurringCommitmentsMonthly" || id === "subscriptionMonthly") {
    return formatMoney(value);
  }
  return formatPercent(value);
}

function ratioHint(ratios: FinancialRatios | undefined, id: keyof FinancialRatios): string {
  if (id === "debtRatio") return "Add liability data to calculate this metric.";
  if (id === "recurringExpenseRatio") {
    if (ratios?.recurringCommitmentsMonthly != null) {
      return `${formatMoney(ratios.recurringCommitmentsMonthly)} / month · share of expenses`;
    }
    return "Fixed and recurring commitments as a share of expenses.";
  }
  if (!ratios || ratios[id] == null) return "Available after enough supporting data exists.";
  return "Calculated from imported activity.";
}
