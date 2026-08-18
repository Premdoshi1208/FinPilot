"""Explainable financial health score (0–100).

The overall score is returned only when enough transaction data exists to
score at least one core component (typically income-backed savings or
expense ratio). Missing dimensions are omitted and remaining weights are
renormalized. The LLM is never used to compute the score.

Components:
- savings_rate (weight 0.25): higher retained income is better
- expense_ratio (weight 0.20): expenses relative to income
- cash_flow_stability (weight 0.20): lower month-to-month net variation
- recurring_burden (weight 0.15): detected recurring costs vs expenses
- anomaly_risk (weight 0.10): presence/severity of statistical anomalies
- emergency_liquidity (weight 0.10): cash vs monthly expenses, only if a
  real account balance has been supplied
"""

from __future__ import annotations

from decimal import Decimal
from statistics import pstdev

from sqlalchemy.orm import Session

from app.services.anomaly_detector import detect_anomalies_from_db
from app.services.balances import account_balance_snapshot
from app.services.financial_engine import calculate_cash_flow_history, calculate_monthly_summary
from app.services.money import ZERO
from app.services.subscription_detector import (
    detect_subscriptions_from_db,
    monthly_commitment_total,
    monthly_subscription_total,
)


COMPONENT_LABELS = {
    "savings_rate": "Savings",
    "expense_ratio": "Expense ratio",
    "cash_flow_stability": "Cash-flow stability",
    "recurring_burden": "Recurring burden",
    "anomaly_risk": "Risk / anomalies",
    "emergency_liquidity": "Liquidity",
}


def _rating(score: int | None) -> str:
    if score is None:
        return "Not available"
    if score >= 80:
        return "Strong"
    if score >= 60:
        return "Fair"
    return "Needs attention"


def _with_meta(component: dict) -> dict:
    score = component.get("score")
    return {
        **component,
        "label": COMPONENT_LABELS.get(component["id"], component["id"]),
        "rating": _rating(int(score) if score is not None else None),
    }


def _clamp(value: float, low: float = 0, high: float = 100) -> float:
    return max(low, min(high, value))


def _savings_component(savings_rate: Decimal | None) -> dict | None:
    if savings_rate is None:
        return None
    rate = float(savings_rate)
    if rate >= 20:
        score = 100
    elif rate >= 0:
        score = 50 + (rate / 20) * 50
    else:
        score = max(0, 50 + rate * 2)
    return {
        "id": "savings_rate",
        "score": round(score),
        "weight": 0.25,
        "reason": f"This month's savings rate is {rate:.1f}% of income.",
    }


def _expense_component(income: Decimal, expenses: Decimal) -> dict | None:
    if income <= ZERO:
        return None
    ratio = float((expenses / income) * Decimal("100"))
    if ratio <= 50:
        score = 100
    elif ratio <= 80:
        score = 85 - (ratio - 50) * (35 / 30)
    elif ratio <= 100:
        score = 50 - (ratio - 80) * 1.5
    else:
        score = max(0, 20 - (ratio - 100) * 0.5)
    return {
        "id": "expense_ratio",
        "score": round(_clamp(score)),
        "weight": 0.20,
        "reason": f"Expenses are {ratio:.1f}% of this month's income.",
    }


def _stability_component(history: list[dict]) -> dict | None:
    if len(history) < 3:
        return None
    nets = [float(row["net_cash_flow"]) for row in history]
    mean_abs = sum(abs(value) for value in nets) / len(nets)
    if mean_abs < 1:
        score = 70
        reason = "Recent monthly cash flow is small, so stability is only moderately informative."
    else:
        variation = pstdev(nets) / mean_abs
        score = _clamp(100 - variation * 55)
        reason = f"Month-to-month cash-flow variation coefficient is {variation:.2f}."
    return {
        "id": "cash_flow_stability",
        "score": round(score),
        "weight": 0.20,
        "reason": reason,
    }


def _recurring_component(
    expenses: Decimal,
    essential_monthly: Decimal,
    subscription_monthly: Decimal,
) -> dict | None:
    if expenses <= ZERO:
        return None
    essential_ratio = float((essential_monthly / expenses) * Decimal("100"))
    subscription_ratio = float((subscription_monthly / expenses) * Decimal("100"))

    # Essential housing/utilities are obligations, not discretionary waste.
    if essential_ratio <= 50:
        essential_score = 90
    elif essential_ratio <= 80:
        essential_score = 68
    else:
        essential_score = 55

    subscription_score = _clamp(100 - subscription_ratio * 5)
    score = round(0.7 * essential_score + 0.3 * subscription_score)
    return {
        "id": "recurring_burden",
        "score": round(_clamp(score)),
        "weight": 0.15,
        "reason": (
            f"Essential recurring commitments are {essential_ratio:.1f}% of expenses; "
            f"subscriptions are {subscription_ratio:.1f}%."
        ),
    }


def _anomaly_component(anomalies: list[dict]) -> dict:
    if not anomalies:
        return {
            "id": "anomaly_risk",
            "score": 90,
            "weight": 0.10,
            "reason": "No material statistical anomalies were detected.",
        }
    critical = sum(1 for item in anomalies if item.get("severity") == "critical")
    score = _clamp(80 - len(anomalies) * 8 - critical * 10)
    return {
        "id": "anomaly_risk",
        "score": round(score),
        "weight": 0.10,
        "reason": f"{len(anomalies)} material anomalies were detected ({critical} critical).",
    }


def _liquidity_component(cash_available: float | None, expenses: Decimal) -> dict | None:
    if cash_available is None or expenses <= ZERO:
        return None
    months = float(Decimal(str(cash_available)) / expenses)
    if months >= 6:
        score = 100
    elif months >= 3:
        score = 75 + (months - 3) * (25 / 3)
    elif months >= 1:
        score = 45 + (months - 1) * 15
    else:
        score = months * 45
    return {
        "id": "emergency_liquidity",
        "score": round(_clamp(score)),
        "weight": 0.10,
        "reason": f"Supplied cash covers about {months:.1f} months of current expenses.",
    }


def calculate_health_score(db: Session) -> dict | None:
    summary = calculate_monthly_summary(db)
    if summary["transaction_count"] == 0:
        return None

    history = calculate_cash_flow_history(db, months=6)
    subscriptions = detect_subscriptions_from_db(db)
    essential_monthly = monthly_commitment_total(subscriptions)
    subscription_monthly = monthly_subscription_total(subscriptions)
    anomalies = detect_anomalies_from_db(db)
    snapshot = account_balance_snapshot(db)

    components = [
        item
        for item in [
            _savings_component(summary["savings_rate"]),
            _expense_component(summary["income"], summary["expenses"]),
            _stability_component(history),
            _recurring_component(summary["expenses"], essential_monthly, subscription_monthly),
            _anomaly_component(anomalies),
            _liquidity_component(snapshot["cash_available"], summary["expenses"]),
        ]
        if item is not None
    ]

    core = [item for item in components if item["id"] in {"savings_rate", "expense_ratio"}]
    if not core:
        return None

    labeled = [_with_meta(item) for item in components]
    known_ids = {item["id"] for item in labeled}
    if "emergency_liquidity" not in known_ids:
        labeled.append(
            {
                "id": "emergency_liquidity",
                "score": None,
                "weight": 0,
                "reason": "Add account balances to calculate liquidity.",
                "label": COMPONENT_LABELS["emergency_liquidity"],
                "rating": "Not available",
            }
        )

    scored = [item for item in labeled if item.get("score") is not None]
    total_weight = sum(item["weight"] for item in scored)
    overall = sum(item["score"] * item["weight"] for item in scored) / total_weight
    value = int(round(overall))
    if value >= 80:
        band = "Good"
    elif value >= 60:
        band = "Fair"
    else:
        band = "Needs attention"
    return {
        "value": value,
        "band": band,
        "components": labeled,
    }
