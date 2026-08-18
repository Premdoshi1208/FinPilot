from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.transaction import Transaction
from app.services.analytics_engine import build_analytics_summary
from app.services.anomaly_detector import detect_anomalies_from_db
from app.services.balances import account_balance_snapshot
from app.services.cashflow_forecast import build_cash_flow_series, latest_contiguous_history
from app.services.financial_engine import calculate_cash_flow_history, calculate_monthly_summary
from app.services.health_score import calculate_health_score
from app.services.money import ZERO, json_safe
from app.services.subscription_detector import (
    commitment_items,
    detect_subscriptions_from_db,
    monthly_commitment_total,
    monthly_recurring_total,
    monthly_subscription_total,
    subscription_items,
)


def top_merchants(db: Session, limit: int = 8) -> list[dict]:
    summary = calculate_monthly_summary(db)
    stmt = (
        select(
            Transaction.merchant,
            func.sum(Transaction.amount).label("total"),
            func.count(Transaction.id).label("count"),
        )
        .where(
            Transaction.transaction_date >= summary["period_start"],
            Transaction.transaction_date <= summary["period_end"],
            Transaction.amount < 0,
        )
        .group_by(Transaction.merchant)
        .order_by(func.sum(Transaction.amount))
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    return [
        {
            "merchant": merchant,
            "amount": float(abs(Decimal(total)).quantize(Decimal("0.01"))),
            "count": count,
        }
        for merchant, total, count in rows
    ]


def build_structured_facts(db: Session) -> dict:
    summary = calculate_monthly_summary(db)
    history = latest_contiguous_history(calculate_cash_flow_history(db, months=12))[-6:]
    recurring = detect_subscriptions_from_db(db)
    subscriptions = subscription_items(recurring)
    commitments = commitment_items(recurring)
    anomalies = detect_anomalies_from_db(db)
    snapshot = account_balance_snapshot(db)
    health = calculate_health_score(db)
    analytics = build_analytics_summary(db)
    series = build_cash_flow_series(db)
    forecast = [point for point in series if point.get("forecast")]
    start_balance = Decimal("0")
    historical = [point for point in series if not point.get("forecast")]
    if historical:
        start_balance = Decimal(str(historical[-1]["balance"]))

    return json_safe(
        {
            "aiAvailable": get_settings().groq_configured,
            "transactionCount": summary["transaction_count"],
            "periodStart": summary["period_start"],
            "periodEnd": summary["period_end"],
            "monthly": {
                "income": float(summary["income"]),
                "expenses": float(summary["expenses"]),
                "netCashFlow": float(summary["net_cash_flow"]),
                "savingsRatePercent": float(summary["savings_rate"])
                if summary["savings_rate"] is not None
                else None,
            },
            "balances": snapshot,
            "health": health,
            "analytics": analytics,
            "topMerchants": top_merchants(db),
            "recurringPayments": recurring[:16],
            "subscriptions": subscriptions[:12],
            "recurringCommitments": commitments[:12],
            "monthlyRecurringTotal": float(monthly_recurring_total(recurring)),
            "monthlySubscriptionTotal": float(monthly_subscription_total(recurring)),
            "monthlyCommitmentTotal": float(monthly_commitment_total(recurring)),
            "anomalies": anomalies[:12],
            "cashFlowHistory": history,
            "forecast": forecast,
            "hasForecast": len(forecast) > 0,
            "relativeCashFlow": snapshot["cash_available"] is None,
        }
    )


def expected_month_flows(db: Session) -> dict:
    history = calculate_cash_flow_history(db, months=3)
    if not history:
        return {"income": ZERO, "expenses": ZERO, "net": ZERO, "months": 0}
    income = sum((Decimal(str(row["income"])) for row in history), ZERO) / Decimal(len(history))
    expenses = sum((Decimal(str(row["expenses"])) for row in history), ZERO) / Decimal(len(history))
    return {
        "income": income.quantize(Decimal("0.01")),
        "expenses": expenses.quantize(Decimal("0.01")),
        "net": (income - expenses).quantize(Decimal("0.01")),
        "months": len(history),
    }
