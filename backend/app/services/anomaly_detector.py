"""Explainable statistical anomaly detection over stored transactions.

Flags only material outliers using median baselines, robust z-scores,
and period-over-period category changes. Trivial differences are ignored.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.services.financial_engine import calculate_cash_flow_history, get_month_bounds
from app.services.money import (
    ZERO,
    as_calendar_date,
    as_money,
    as_ratio,
    calendar_date_label,
    format_usd,
)
from app.services.subscription_detector import (
    SimpleTransaction,
    detect_subscriptions,
    normalize_merchant,
    transactions_from_db,
)


MIN_ABS_IMPACT = Decimal("50.00")
MIN_MERCHANT_HISTORY = 4
ROBUST_Z_THRESHOLD = Decimal("3.5")
CATEGORY_SPIKE_RATIO = Decimal("1.75")
LARGE_TX_Z = Decimal("4.0")


def _median(values: list[Decimal]) -> Decimal:
    if not values:
        return ZERO
    ordered = sorted(values)
    count = len(ordered)
    mid = count // 2
    if count % 2:
        return ordered[mid]
    return ((ordered[mid - 1] + ordered[mid]) / Decimal("2")).quantize(Decimal("0.0001"))


def _mad(values: list[Decimal], center: Decimal) -> Decimal:
    if not values:
        return ZERO
    deviations = [abs(value - center) for value in values]
    return _median(deviations)


def _robust_z(value: Decimal, center: Decimal, mad: Decimal) -> Decimal:
    if mad <= ZERO:
        return ZERO
    return (Decimal("0.6745") * (value - center) / mad).quantize(Decimal("0.01"))


def detect_anomalies(transactions: list[SimpleTransaction], today: date | None = None) -> list[dict]:
    today = today or date.today()
    current_start, current_end = get_month_bounds(today)
    findings: list[dict] = []

    outflows = [row for row in transactions if row.amount < ZERO]
    if not outflows:
        return []

    abs_amounts = [abs(row.amount) for row in outflows]
    global_median = _median(abs_amounts)
    global_mad = _mad(abs_amounts, global_median)
    subscriptions = detect_subscriptions(transactions)
    subscription_keys = {item.get("normalizedMerchant") for item in subscriptions}

    merchant_groups: dict[str, list[SimpleTransaction]] = defaultdict(list)
    for row in outflows:
        merchant_groups[normalize_merchant(row.merchant)].append(row)

    for rows in merchant_groups.values():
        rows = sorted(rows, key=lambda item: (item.date, item.id))
        if len(rows) < MIN_MERCHANT_HISTORY:
            continue
        history = rows[:-1]
        latest = rows[-1]
        history_amounts = [abs(item.amount) for item in history]
        center = _median(history_amounts)
        mad = _mad(history_amounts, center)
        latest_amount = abs(latest.amount)
        if latest_amount < MIN_ABS_IMPACT:
            continue
        if mad <= ZERO:
            z_score = Decimal("10") if latest_amount >= center * Decimal("3") else ZERO
        else:
            z_score = _robust_z(latest_amount, center, mad)
        if center > ZERO and latest_amount >= center * Decimal("3") and z_score >= ROBUST_Z_THRESHOLD:
            multiplier = (latest_amount / center).quantize(Decimal("0.1"))
            findings.append(
                {
                    "type": "merchant_outlier",
                    "severity": "critical" if latest_amount >= center * Decimal("5") else "anomaly",
                    "title": f"Unusual charge at {latest.merchant}",
                    "description": (
                        f"Observed {format_usd(latest_amount)} versus a typical "
                        f"{format_usd(center)} outflow at this merchant ({multiplier}×)."
                    ),
                    "financialImpact": as_money(latest_amount),
                    "confidence": as_ratio(min(Decimal("0.92"), Decimal("0.55") + z_score / Decimal("20"))),
                    "evidence": [
                        {"label": "Observed transaction", "detail": format_usd(latest_amount), "transactionIds": [str(latest.id)]},
                        {"label": "Typical outflow", "detail": format_usd(center), "transactionIds": []},
                        {"label": "Difference", "detail": f"{multiplier}×", "transactionIds": []},
                        {"label": "Date", "detail": calendar_date_label(latest.date), "transactionIds": []},
                        {"label": "Category", "detail": latest.category or "Uncategorized", "transactionIds": []},
                    ],
                    "transactionDate": as_calendar_date(latest.date).isoformat(),
                    "transactionIds": [str(latest.id)],
                }
            )

    if global_mad > ZERO:
        seen_merchants: set[str] = set()
        for row in sorted(outflows, key=lambda item: abs(item.amount), reverse=True):
            merchant_key = normalize_merchant(row.merchant)
            if merchant_key in subscription_keys or merchant_key in seen_merchants:
                continue
            amount = abs(row.amount)
            if amount < Decimal("200"):
                continue
            z_score = _robust_z(amount, global_median, global_mad)
            if z_score >= LARGE_TX_Z and amount >= global_median * Decimal("4"):
                seen_merchants.add(merchant_key)
                multiplier = (amount / global_median).quantize(Decimal("0.1")) if global_median > ZERO else Decimal("0")
                findings.append(
                    {
                        "type": "large_transaction",
                        "severity": "anomaly",
                        "title": f"Unusually large transaction at {row.merchant}",
                        "description": (
                            f"Observed {format_usd(amount)} versus a typical "
                            f"{format_usd(global_median)} outflow ({multiplier}×)."
                        ),
                        "financialImpact": as_money(amount),
                        "confidence": as_ratio(min(Decimal("0.9"), Decimal("0.5") + z_score / Decimal("16"))),
                        "evidence": [
                            {"label": "Observed transaction", "detail": format_usd(amount), "transactionIds": [str(row.id)]},
                            {"label": "Typical outflow", "detail": format_usd(global_median), "transactionIds": []},
                            {"label": "Difference", "detail": f"{multiplier}×", "transactionIds": []},
                            {"label": "Date", "detail": calendar_date_label(row.date), "transactionIds": []},
                            {"label": "Category", "detail": row.category or "Uncategorized", "transactionIds": []},
                        ],
                        "transactionDate": as_calendar_date(row.date).isoformat(),
                        "transactionIds": [str(row.id)],
                    }
                )

    category_months: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(lambda: ZERO))
    for row in outflows:
        month_key = row.date.replace(day=1).isoformat()
        category = row.category or "Uncategorized"
        category_months[category][month_key] += abs(row.amount)

    current_key = current_start.isoformat()
    for category, months in category_months.items():
        previous_totals = [total for key, total in months.items() if key != current_key]
        current_total = months.get(current_key, ZERO)
        if len(previous_totals) < 3 or current_total < MIN_ABS_IMPACT:
            continue
        baseline = _median(previous_totals)
        if baseline <= ZERO:
            continue
        if current_total >= baseline * CATEGORY_SPIKE_RATIO and (current_total - baseline) >= MIN_ABS_IMPACT:
            delta = current_total - baseline
            findings.append(
                {
                    "type": "category_spike",
                    "severity": "critical" if current_total >= baseline * Decimal("2.5") else "anomaly",
                    "title": f"{category} spending is above baseline",
                    "description": (
                        f"{category} spending this month is {format_usd(current_total)} versus a "
                        f"{format_usd(baseline)} historical median."
                    ),
                    "financialImpact": as_money(delta),
                    "confidence": as_ratio(Decimal("0.72")),
                    "evidence": [
                        {
                            "label": "Category baseline",
                            "detail": f"{baseline:.2f}",
                            "transactionIds": [],
                        }
                    ],
                    "transactionIds": [
                        str(row.id)
                        for row in outflows
                        if (row.category or "Uncategorized") == category
                        and current_start <= row.date <= current_end
                    ],
                }
            )

    for item in subscriptions:
        ids = {value for value in item.get("transactionIds", [])}
        related = [row for row in outflows if str(row.id) in ids]
        if len(related) < 3:
            continue
        related = sorted(related, key=lambda row: row.date)
        first_amount = abs(related[0].amount)
        last_amount = abs(related[-1].amount)
        median_amount = _median([abs(row.amount) for row in related])
        if (
            first_amount > ZERO
            and last_amount >= first_amount * Decimal("1.25")
            and last_amount >= median_amount * Decimal("1.2")
            and (last_amount - first_amount) >= MIN_ABS_IMPACT
        ):
            findings.append(
                {
                    "type": "recurring_increase",
                    "severity": "opportunity",
                    "title": f"Rising recurring cost at {item['merchant']}",
                    "description": (
                        f"The latest recurring charge of {format_usd(last_amount)} is higher than "
                        f"the earlier {format_usd(first_amount)} payment for this merchant."
                    ),
                    "financialImpact": as_money(last_amount - first_amount),
                    "confidence": as_ratio(Decimal("0.68")),
                    "evidence": [
                        {
                            "label": "Recurring merchant",
                            "detail": item["merchant"],
                            "transactionIds": item.get("transactionIds") or [],
                        }
                    ],
                    "transactionIds": item.get("transactionIds") or [],
                }
            )

    return _dedupe(findings)


def detect_cash_flow_anomalies_from_history(history: list[dict]) -> list[dict]:
    if len(history) < 3:
        return []
    recent = history[-3:]
    nets = [Decimal(str(row["net_cash_flow"])) for row in recent]
    if not (nets[0] > nets[1] > nets[2]):
        return []
    latest = nets[2]
    earlier = nets[0]
    drop = earlier - latest
    if drop < Decimal("200") and (earlier == ZERO or drop / abs(earlier) < Decimal("0.2")):
        return []
    if latest >= ZERO and drop < Decimal("500"):
        return []
    return [
        {
            "type": "cash_flow_deterioration",
            "severity": "critical" if latest < ZERO else "anomaly",
            "title": "Cash flow has deteriorated across recent months",
            "description": (
                f"Net cash flow declined from {format_usd(earlier)} to {format_usd(latest)} over the last three months."
            ),
            "financialImpact": as_money(drop),
            "confidence": as_ratio(Decimal("0.7")),
            "evidence": [
                {
                    "label": "Three-month net cash flow",
                    "detail": ", ".join(f"{value:.2f}" for value in nets),
                    "transactionIds": [],
                }
            ],
            "transactionIds": [],
        }
    ]


def detect_anomalies_from_db(db: Session, today: date | None = None) -> list[dict]:
    transactions = transactions_from_db(db)
    findings = detect_anomalies(transactions, today=today)
    history = calculate_cash_flow_history(db, months=6)
    findings.extend(detect_cash_flow_anomalies_from_history(history))
    return _dedupe(findings)


def _dedupe(findings: list[dict]) -> list[dict]:
    seen: set[tuple] = set()
    unique: list[dict] = []
    for item in findings:
        key = (item.get("type"), item.get("title"), tuple(item.get("transactionIds") or []))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    unique.sort(key=lambda item: abs(item.get("financialImpact") or 0), reverse=True)
    return unique[:25]
