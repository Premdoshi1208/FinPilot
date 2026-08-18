from pydantic import Field

from app.schemas.transaction import CamelModel, TransactionRead


class MetricValue(CamelModel):
    value: float | None = None
    currency: str | None = None
    as_of: str | None = None
    context: str | None = None


class HealthComponentRead(CamelModel):
    id: str
    label: str
    score: int | None = None
    rating: str
    reason: str
    weight: float | None = None


class CashFlowPoint(CamelModel):
    date: str
    balance: float
    forecast: bool = False


class InsightEvidence(CamelModel):
    label: str
    detail: str | None = None
    transaction_ids: list[str] | None = None


class FinancialInsightRead(CamelModel):
    id: str
    severity: str
    category: str
    title: str
    description: str
    financial_impact: float | None = None
    currency: str | None = None
    confidence: float | None = None
    source_agent: str
    evidence: list[InsightEvidence] = Field(default_factory=list)
    timestamp: str
    recommended_action: str | None = None


class AgentRead(CamelModel):
    id: str
    name: str
    status: str
    last_run_at: str | None = None
    last_duration_ms: int | None = None


class DashboardSummary(CamelModel):
    net_worth: MetricValue
    cash_available: MetricValue
    monthly_cash_flow: MetricValue
    financial_health: MetricValue
    cash_flow: list[CashFlowPoint]
    recent_transactions: list[TransactionRead]
    insights: list[FinancialInsightRead]
    agents: list[AgentRead]
    health_breakdown: list[HealthComponentRead] = Field(default_factory=list)
    savings_rate: float | None = None
