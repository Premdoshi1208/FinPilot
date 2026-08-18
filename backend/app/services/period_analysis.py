"""Deterministic month-over-month and overspending views for Ask FinPilot."""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.services.financial_engine import get_month_bounds
from app.services.money import (
    ZERO,
    as_calendar_date,
    as_money,
    calendar_date_label,
)
from app.services.subscription_detector import classify_recurring, normalize_merchant


MONTH_NUMBERS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sept": 9,
    "sep": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

ESSENTIAL_CATEGORIES = {
    "housing",
    "rent",
    "mortgage",
    "bills",
    "utilities",
    "utility",
    "transport",
    "transportation",
    "transit",
    "insurance",
    "loan",
    "loans",
}

SKIP_ACTIONABLE_CATEGORIES = {
    "groceries",
    "food",
    "food & drink",
    "income",
}
DRIVER_MIN_DELTA = Decimal("25.00")
UNCHANGED_MAX_DELTA = Decimal("5.00")
ACTIONABLE_MIN_AMOUNT = Decimal("75.00")


def _shift_month(target: date, delta: int) -> date:
    index = target.year * 12 + (target.month - 1) + delta
    year, month0 = divmod(index, 12)
    return date(year, month0 + 1, 1)


def _month_label(value: date) -> str:
    return value.strftime("%B %Y")


def _essential_category(category: str | None) -> bool:
    return (category or "").strip().casefold() in ESSENTIAL_CATEGORIES


def _is_essential_merchant(merchant: str, category: str | None) -> bool:
    _kind, _commitment_type, _label, essential = classify_recurring(merchant, category)
    return bool(essential) or _essential_category(category)


def months_with_activity(db: Session) -> list[date]:
    year_col = func.extract("year", Transaction.transaction_date)
    month_col = func.extract("month", Transaction.transaction_date)
    stmt = select(year_col, month_col).group_by(year_col, month_col).order_by(year_col, month_col)
    return [date(int(year_raw), int(month_raw), 1) for year_raw, month_raw in db.execute(stmt).all()]


def mentioned_month(question: str, available: list[date]) -> date | None:
    text = (question or "").casefold()
    for name, number in sorted(MONTH_NUMBERS.items(), key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"\b{name}\b", text):
            matches = [month for month in available if month.month == number]
            return max(matches) if matches else None
    if "last month" in text:
        if len(available) >= 2:
            latest = available[-1]
            today_month = date.today().replace(day=1)
            if latest == today_month and len(available) >= 2:
                return available[-2]
            previous = _shift_month(date.today(), -1)
            if previous in available:
                return previous
            return available[-2] if len(available) >= 2 else available[-1]
        return available[-1] if available else None
    return None


def _merchant_totals(db: Session, start: date, end: date) -> dict[str, dict]:
    stmt = (
        select(
            Transaction.merchant,
            func.min(Transaction.category),
            func.sum(Transaction.amount),
            func.min(Transaction.transaction_date),
        )
        .where(
            Transaction.transaction_date.between(start, end),
            Transaction.amount < 0,
        )
        .group_by(Transaction.merchant)
    )
    result: dict[str, dict] = {}
    for merchant, category, total, first_date in db.execute(stmt).all():
        tx_date = as_calendar_date(first_date)
        result[normalize_merchant(merchant)] = {
            "merchant": merchant,
            "category": category or "Uncategorized",
            "amount": abs(Decimal(total)),
            "transactionDate": tx_date.isoformat(),
            "displayDate": calendar_date_label(tx_date),
        }
    return result


def compare_expense_months(db: Session, target: date) -> dict:
    start, end = get_month_bounds(target)
    previous = _shift_month(target, -1)
    previous_start, previous_end = get_month_bounds(previous)
    current = _merchant_totals(db, start, end)
    prior = _merchant_totals(db, previous_start, previous_end)

    current_total = sum((item["amount"] for item in current.values()), ZERO)
    previous_total = sum((item["amount"] for item in prior.values()), ZERO)
    expense_delta = current_total - previous_total

    increase_drivers: list[dict] = []
    small_changes: list[dict] = []
    baseline_unchanged: list[dict] = []
    decreases: list[dict] = []

    keys = set(current) | set(prior)
    for key in keys:
        now = current.get(key)
        then = prior.get(key)
        now_amount = Decimal(str(now["amount"])) if now else ZERO
        then_amount = Decimal(str(then["amount"])) if then else ZERO
        change = now_amount - then_amount
        sample = now or then or {}
        row = {
            "merchant": sample.get("merchant"),
            "category": sample.get("category"),
            "amount": as_money(now_amount) or 0.0,
            "previousAmount": as_money(then_amount) or 0.0,
            "change": as_money(change) or 0.0,
            "transactionDate": sample.get("transactionDate"),
            "displayDate": sample.get("displayDate"),
            "essential": _is_essential_merchant(sample.get("merchant") or "", sample.get("category")),
        }
        if change >= DRIVER_MIN_DELTA:
            increase_drivers.append(row)
        elif change <= -DRIVER_MIN_DELTA:
            decreases.append(row)
        elif abs(change) < UNCHANGED_MAX_DELTA and then_amount > ZERO:
            row["note"] = "Unchanged versus the previous month. Explains spending level, not the increase."
            baseline_unchanged.append(row)
        elif abs(change) >= UNCHANGED_MAX_DELTA:
            small_changes.append(row)

    increase_drivers.sort(key=lambda item: Decimal(str(item["change"])), reverse=True)
    baseline_unchanged.sort(key=lambda item: Decimal(str(item["amount"])), reverse=True)
    small_changes.sort(key=lambda item: abs(Decimal(str(item["change"]))), reverse=True)

    return {
        "targetMonth": _month_label(target),
        "previousMonth": _month_label(previous),
        "targetPeriod": target.strftime("%Y-%m"),
        "previousPeriod": previous.strftime("%Y-%m"),
        "targetExpenses": as_money(current_total) or 0.0,
        "previousExpenses": as_money(previous_total) or 0.0,
        "expenseChange": as_money(expense_delta) or 0.0,
        "increaseDrivers": increase_drivers,
        "smallChanges": small_changes,
        "baselineUnchanged": baseline_unchanged,
        "decreases": decreases,
        "interpretation": (
            "Use increaseDrivers as the cause of the month-over-month increase. "
            "baselineUnchanged items explain the spending level and must not be cited as the reason "
            "the month was more expensive."
        ),
    }


def comparison_for_question(db: Session, question: str) -> dict | None:
    available = months_with_activity(db)
    if not available:
        return None
    target = mentioned_month(question, available)
    if target is None:
        latest = available[-1]
        today_month = date.today().replace(day=1)
        target = available[-2] if latest == today_month and len(available) >= 2 else latest
    return compare_expense_months(db, target)


def overspending_analysis(db: Session, facts: dict) -> dict:
    commitments = facts.get("recurringCommitments") or []
    essential_commitments = [item for item in commitments if item.get("essential")]
    largest = None
    if essential_commitments:
        largest = max(essential_commitments, key=lambda item: Decimal(str(item.get("averageAmount") or 0)))
        largest = {
            "merchant": largest.get("merchant"),
            "amount": largest.get("averageAmount"),
            "category": largest.get("category"),
            "displayLabel": largest.get("displayLabel"),
            "note": (
                "Largest essential fixed commitment. Mention only as housing/fixed cost context. "
                "Do not call this overspending."
            ),
        }

    actionable_purchases = _recent_discretionary_purchases(db)
    anomaly_rows = []
    for item in facts.get("anomalies") or []:
        if item.get("type") not in {"merchant_outlier", "large_transaction", "category_spike"}:
            continue
        if item.get("type") == "category_spike":
            category = (item.get("title") or "").split(" spending")[0]
            if _essential_category(category):
                continue
        merchant = _merchant_from_title(item.get("title") or "")
        category = None
        for evidence in item.get("evidence") or []:
            if evidence.get("label") == "Category":
                category = evidence.get("detail")
        if merchant and _is_essential_merchant(merchant, category):
            continue
        anomaly_rows.append(
            {
                "title": item.get("title"),
                "type": item.get("type"),
                "amount": item.get("financialImpact"),
                "merchant": merchant,
                "transactionDate": item.get("transactionDate"),
                "displayDate": _display_date_from_anomaly(item),
            }
        )

    breakdown = (facts.get("analytics") or {}).get("categoryBreakdown") or []
    rising = [
        {
            "category": row.get("category"),
            "thisMonth": row.get("thisMonth"),
            "previousMonth": row.get("previousMonth"),
            "change": row.get("change"),
        }
        for row in breakdown
        if Decimal(str(row.get("change") or 0)) >= DRIVER_MIN_DELTA
        and not _essential_category(row.get("category"))
    ]

    subscriptions = [
        {
            "merchant": item.get("merchant"),
            "amount": item.get("averageAmount"),
            "annualizedCost": item.get("annualizedCost"),
        }
        for item in (facts.get("subscriptions") or [])
    ]

    return {
        "interpretation": (
            "Overspending means discretionary or anomalous spend that can be changed. "
            "Do not equate essential housing, utilities, transit, insurance, or loan payments with overspending."
        ),
        "largestFixedCommitment": largest,
        "actionablePurchases": actionable_purchases,
        "anomalies": anomaly_rows,
        "risingDiscretionaryCategories": rising,
        "subscriptions": subscriptions,
    }


def _recent_discretionary_purchases(db: Session, days: int = 120) -> list[dict]:
    cutoff = date.today() - timedelta(days=days)
    stmt = (
        select(Transaction)
        .where(
            Transaction.transaction_date >= cutoff,
            Transaction.amount < 0,
        )
        .order_by(Transaction.amount.asc(), Transaction.transaction_date.desc())
        .limit(25)
    )
    rows = []
    seen: set[str] = set()
    for row in db.scalars(stmt).all():
        amount = abs(Decimal(row.amount))
        if amount < ACTIONABLE_MIN_AMOUNT:
            continue
        if _is_essential_merchant(row.merchant, row.category):
            continue
        if (row.category or "").strip().casefold() in SKIP_ACTIONABLE_CATEGORIES:
            continue
        key = normalize_merchant(row.merchant)
        if key in seen:
            continue
        seen.add(key)
        tx_date = as_calendar_date(row.transaction_date)
        rows.append(
            {
                "merchant": row.merchant,
                "amount": as_money(amount) or 0.0,
                "category": row.category or "Uncategorized",
                "transactionDate": tx_date.isoformat(),
                "displayDate": calendar_date_label(tx_date),
            }
        )
    return rows[:8]


def _merchant_from_title(title: str) -> str | None:
    match = re.search(r" at (.+)$", title)
    return match.group(1).strip() if match else None


def _display_date_from_anomaly(item: dict) -> str | None:
    if item.get("transactionDate"):
        try:
            parsed = date.fromisoformat(str(item["transactionDate"])[:10])
            return calendar_date_label(parsed)
        except ValueError:
            return str(item["transactionDate"])
    for evidence in item.get("evidence") or []:
        if evidence.get("label") == "Date":
            return evidence.get("detail")
    return None
