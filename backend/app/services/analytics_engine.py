from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.services.cashflow_forecast import latest_contiguous_year_months
from app.services.financial_engine import calculate_monthly_summary, resolve_reporting_month
from app.services.money import ZERO, as_money, as_ratio, percent_to_ratio
from app.services.subscription_detector import (
    detect_subscriptions_from_db,
    monthly_recurring_total,
    monthly_subscription_total,
)


def _month_bounds(target: date) -> tuple[date, date]:
    start = target.replace(day=1)
    end = target.replace(day=monthrange(target.year, target.month)[1])
    return start, end


def _previous_month(target: date) -> date:
    first = target.replace(day=1)
    return first - timedelta(days=1)


def spending_by_category(
    db: Session,
    target_date: date | None = None,
) -> list[dict]:
    target = resolve_reporting_month(db, target_date)
    start, end = _month_bounds(target)
    previous_start, previous_end = _month_bounds(_previous_month(target))

    def totals(range_start: date, range_end: date) -> dict[str, Decimal]:
        stmt = (
            select(
                Transaction.category,
                func.sum(Transaction.amount).label("total"),
            )
            .where(
                Transaction.transaction_date.between(range_start, range_end),
                Transaction.amount < 0,
            )
            .group_by(Transaction.category)
        )
        return {
            (category or "Uncategorized"): abs(Decimal(total))
            for category, total in db.execute(stmt).all()
        }

    current = totals(start, end)
    previous = totals(previous_start, previous_end)
    total_spending = sum(current.values(), ZERO)

    result = []
    for category, amount in sorted(current.items(), key=lambda item: item[1], reverse=True):
        share = amount / total_spending if total_spending > ZERO else ZERO
        result.append(
            {
                "category": category,
                "amount": as_money(amount) or 0.0,
                "share": as_ratio(share),
                "previousAmount": as_money(previous.get(category, ZERO)) or 0.0,
            }
        )
    return result


def income_vs_expenses(
    db: Session,
    months: int = 6,
) -> list[dict]:
    year_col = func.extract("year", Transaction.transaction_date)
    month_col = func.extract("month", Transaction.transaction_date)

    stmt = (
        select(
            year_col.label("year"),
            month_col.label("month"),
            func.sum(Transaction.amount)
            .filter(Transaction.amount > 0)
            .label("income"),
            func.sum(Transaction.amount)
            .filter(Transaction.amount < 0)
            .label("expenses"),
        )
        .group_by(year_col, month_col)
        .order_by(year_col.desc(), month_col.desc())
        .limit(24)
    )

    rows = db.execute(stmt).all()
    result = []
    for year_raw, month_raw, income_raw, expenses_raw in reversed(rows):
        income = Decimal(income_raw or ZERO)
        expenses = abs(Decimal(expenses_raw or ZERO))
        result.append(
            {
                "period": f"{int(year_raw):04d}-{int(month_raw):02d}",
                "income": as_money(income) or 0.0,
                "expenses": as_money(expenses) or 0.0,
            }
        )
    contiguous = set(latest_contiguous_year_months([row["period"] for row in result]))
    filtered = [row for row in result if row["period"] in contiguous]
    return filtered[-months:]


def spending_trend(
    db: Session,
    target_date: date | None = None,
) -> list[dict]:
    target = resolve_reporting_month(db, target_date)
    start, end = _month_bounds(target)
    stmt = (
        select(
            Transaction.transaction_date,
            func.sum(Transaction.amount).label("total"),
        )
        .where(
            Transaction.transaction_date.between(start, end),
            Transaction.amount < 0,
        )
        .group_by(Transaction.transaction_date)
        .order_by(Transaction.transaction_date)
    )
    rows = db.execute(stmt).all()
    return [
        {
            "date": transaction_date.isoformat(),
            "amount": as_money(abs(Decimal(total))) or 0.0,
        }
        for transaction_date, total in rows
    ]


def category_breakdown(
    db: Session,
    target_date: date | None = None,
) -> list[dict]:
    target = resolve_reporting_month(db, target_date)
    current_start, current_end = _month_bounds(target)
    previous_target = _previous_month(target)
    previous_start, previous_end = _month_bounds(previous_target)

    def totals(start: date, end: date) -> dict[str, Decimal]:
        stmt = (
            select(
                Transaction.category,
                func.sum(Transaction.amount),
            )
            .where(
                Transaction.transaction_date.between(start, end),
                Transaction.amount < 0,
            )
            .group_by(Transaction.category)
        )
        return {
            category or "Uncategorized": abs(Decimal(total))
            for category, total in db.execute(stmt).all()
        }

    current = totals(current_start, current_end)
    previous = totals(previous_start, previous_end)
    categories = set(current) | set(previous)
    total_current = sum(current.values(), ZERO)
    result = []
    for category in categories:
        current_amount = current.get(category, ZERO)
        previous_amount = previous.get(category, ZERO)
        change = current_amount - previous_amount
        share = current_amount / total_current if total_current > ZERO else ZERO
        result.append(
            {
                "category": category,
                "thisMonth": as_money(current_amount) or 0.0,
                "previousMonth": as_money(previous_amount) or 0.0,
                "change": as_money(change) or 0.0,
                "share": as_ratio(share) or 0.0,
            }
        )
    return sorted(result, key=lambda item: item["thisMonth"], reverse=True)


def financial_ratios(
    db: Session,
    target_date: date | None = None,
) -> dict:
    summary = calculate_monthly_summary(db, target_date)
    income = summary["income"]
    expenses = summary["expenses"]

    expense_ratio = None
    if income > ZERO:
        expense_ratio = as_ratio(expenses / income)

    savings_rate = percent_to_ratio(summary["savings_rate"])

    recurring_ratio = None
    subscription_ratio = None
    recurring_monthly = None
    subscription_monthly = None
    tx_span = db.scalar(
        select(func.max(Transaction.transaction_date) - func.min(Transaction.transaction_date))
    )
    if tx_span is None:
        span_days = 0
    elif hasattr(tx_span, "days"):
        span_days = tx_span.days
    else:
        span_days = int(tx_span)
    findings = detect_subscriptions_from_db(db)
    recurring_monthly = as_money(monthly_recurring_total(findings))
    subscription_monthly = as_money(monthly_subscription_total(findings))
    if expenses > ZERO and span_days >= 60:
        recurring_total = monthly_recurring_total(findings)
        subscription_total = monthly_subscription_total(findings)
        recurring_ratio = as_ratio(min(Decimal("1"), recurring_total / expenses))
        subscription_ratio = as_ratio(min(Decimal("1"), subscription_total / expenses))

    return {
        "savingsRate": savings_rate,
        "expenseRatio": expense_ratio,
        "debtRatio": None,
        "recurringExpenseRatio": recurring_ratio,
        "subscriptionRatio": subscription_ratio,
        "recurringCommitmentsMonthly": recurring_monthly,
        "subscriptionMonthly": subscription_monthly,
    }


def build_analytics_summary(db: Session) -> dict:
    return {
        "spendingByCategory": spending_by_category(db),
        "incomeVsExpenses": income_vs_expenses(db),
        "spendingTrend": spending_trend(db),
        "categoryBreakdown": category_breakdown(db),
        "ratios": financial_ratios(db),
    }
