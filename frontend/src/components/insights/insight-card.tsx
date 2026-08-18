import { Badge } from "@/components/ui/badge";
import { formatDate, formatMoney, formatPercent } from "@/lib/format";
import type { FinancialInsight, InsightCategory, InsightSeverity } from "@/lib/api";

const SEVERITY_TONE: Record<InsightSeverity, "negative" | "positive" | "warning" | "info"> = {
  critical: "negative",
  opportunity: "positive",
  anomaly: "warning",
  info: "info",
};

const CATEGORY_LABEL: Record<string, string> = {
  subscriptions: "Subscriptions",
  recurring: "Recurring commitments",
  cash_flow: "Cash flow",
  spending: "Spending",
  risk: "Risk",
  savings: "Savings",
  liquidity: "Liquidity",
  data_quality: "Data quality",
  general: "General",
};

function impactLabel(category: InsightCategory): string {
  if (category === "subscriptions") return "Potential spend reviewed";
  if (category === "recurring") return "Annualized commitment";
  if (category === "risk") return "Observed amount";
  return "Financial impact";
}

export function InsightCard({ insight }: { insight: FinancialInsight }) {
  const action =
    insight.recommendedAction &&
    insight.recommendedAction.trim() !== insight.description.trim()
      ? insight.recommendedAction
      : null;

  return (
    <article className="surface-card px-5 py-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={SEVERITY_TONE[insight.severity]}>{insight.severity}</Badge>
        <Badge>{insight.sourceAgent}</Badge>
        <span className="ml-auto text-[12px] text-muted">{formatDate(insight.timestamp)}</span>
      </div>
      <h2 className="mt-2.5 min-w-0 max-w-full text-[15px] font-semibold leading-snug tracking-tight break-words whitespace-normal [overflow-wrap:anywhere] line-clamp-2">
        {insight.title}
      </h2>
      <p className="mt-1.5 text-[13px] leading-relaxed text-secondary">{insight.description}</p>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-[12px] sm:grid-cols-3">
        <div>
          <dt className="text-muted">{impactLabel(insight.category)}</dt>
          <dd className="mt-0.5 tabular text-foreground">
            {insight.financialImpact == null
              ? "Not quantified"
              : formatMoney(insight.financialImpact, insight.currency)}
          </dd>
        </div>
        <div>
          <dt className="text-muted">Confidence</dt>
          <dd className="mt-0.5 tabular text-foreground">
            {insight.confidence == null ? "Not quantified" : formatPercent(insight.confidence)}
          </dd>
        </div>
        <div>
          <dt className="text-muted">Category</dt>
          <dd className="mt-0.5 text-foreground">
            {CATEGORY_LABEL[insight.category] ?? insight.category.replaceAll("_", " ")}
          </dd>
        </div>
      </dl>
      {action ? (
        <p className="mt-3 text-[12px] leading-relaxed text-secondary">
          <span className="font-medium text-foreground">Recommended action. </span>
          {action}
        </p>
      ) : null}
      {insight.evidence && insight.evidence.length > 0 ? (
        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-border pt-3">
          {insight.evidence.map((item) => (
            <Badge key={`${item.label}-${item.detail ?? ""}`}>
              {item.label}
              {item.detail ? ` · ${item.detail}` : ""}
            </Badge>
          ))}
        </div>
      ) : null}
    </article>
  );
}
