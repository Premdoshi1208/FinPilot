from app.schemas.transaction import CamelModel


class SpendingCategory(CamelModel):
    category: str
    amount: float
    share: float | None = None
    previous_amount: float | None = None


class MonthlyFlow(CamelModel):
    period: str
    income: float
    expenses: float


class SpendingTrendPoint(CamelModel):
    date: str
    amount: float


class CategoryBreakdownRow(CamelModel):
    category: str
    this_month: float
    previous_month: float
    change: float
    share: float


class FinancialRatios(CamelModel):
    savings_rate: float | None = None
    expense_ratio: float | None = None
    debt_ratio: float | None = None
    recurring_expense_ratio: float | None = None
    subscription_ratio: float | None = None
    recurring_commitments_monthly: float | None = None
    subscription_monthly: float | None = None


class AnalyticsSummary(CamelModel):
    spending_by_category: list[SpendingCategory]
    income_vs_expenses: list[MonthlyFlow]
    spending_trend: list[SpendingTrendPoint]
    category_breakdown: list[CategoryBreakdownRow]
    ratios: FinancialRatios
