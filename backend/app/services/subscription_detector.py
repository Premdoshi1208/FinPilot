"""Deterministic recurring-payment detector.

Detection uses merchant normalization, amount similarity, and payment cadence.
A pattern is only classified as recurring when there is enough evidence:
at least three similar outflows at an approximately periodic interval.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.services.money import ZERO, as_money, as_ratio, json_safe


MIN_OCCURRENCES = 3
AMOUNT_TOLERANCE = Decimal("0.10")
MAX_AMOUNT_CV = Decimal("0.12")
SKIP_CATEGORIES = {
    "food",
    "food & drink",
    "groceries",
    "dining",
    "restaurants",
    "shopping",
    "travel",
}

HOUSING_CATEGORIES = {"housing", "rent", "mortgage", "home", "real estate"}
UTILITY_CATEGORIES = {"bills", "utilities", "utility", "electric", "water", "gas", "power"}
TRANSIT_CATEGORIES = {"transport", "transportation", "transit", "commute"}
INSURANCE_CATEGORIES = {"insurance"}
LOAN_CATEGORIES = {"loan", "loans", "debt", "credit"}
SUBSCRIPTION_CATEGORIES = {
    "subscriptions",
    "subscription",
    "entertainment",
    "software",
    "streaming",
}

_MERCHANT_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("housing", re.compile(r"residence|apartments?|realty|property|landlord|mortgage|\brent\b")),
    ("utility", re.compile(r"utility|electric|water|power|\bgrid\b|\benergy\b|\bgas\b")),
    ("transit", re.compile(r"transit|metro|subway|\brail\b|bus pass|\btrain\b")),
    ("insurance", re.compile(r"insurance|geico|allstate|state farm")),
    ("loan", re.compile(r"\bloan\b|lending|servicing")),
    (
        "subscription",
        re.compile(
            r"stream|netflix|spotify|hulu|tune|disney|adobe|icloud|github|openai|"
            r"plus|premium|membership|xbox|playstation|youtube"
        ),
    ),
]

COMMITMENT_COPY = {
    "housing": ("recurring_commitment", "Recurring housing payment", True),
    "utility": ("recurring_commitment", "Recurring utility bill", True),
    "transit": ("recurring_commitment", "Recurring transit expense", True),
    "insurance": ("recurring_commitment", "Recurring insurance premium", True),
    "loan": ("recurring_commitment", "Recurring loan payment", True),
    "subscription": ("subscription", "Subscription", False),
    "other": ("recurring_commitment", "Recurring payment", False),
}
CADENCE_WINDOWS: list[tuple[str, int, int, int]] = [
    ("weekly", 7, 5, 9),
    ("biweekly", 14, 11, 18),
    ("monthly", 30, 24, 40),
    ("quarterly", 91, 75, 110),
    ("yearly", 365, 320, 410),
]


@dataclass(frozen=True)
class SimpleTransaction:
    id: int
    date: date
    merchant: str
    amount: Decimal
    category: str | None = None


def normalize_merchant(name: str) -> str:
    text = name.casefold()
    text = re.sub(r"[#*]\s*\d+", " ", text)
    text = re.sub(r"\b(inc|llc|ltd|co|corp)\b\.?", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def _median_decimal(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    count = len(ordered)
    midpoint = count // 2
    if count % 2:
        return ordered[midpoint]
    return ((ordered[midpoint - 1] + ordered[midpoint]) / Decimal("2")).quantize(
        Decimal("0.0001")
    )


def _classify_cadence(median_gap: float) -> str | None:
    for frequency, expected, low, high in CADENCE_WINDOWS:
        if low <= median_gap <= high:
            return frequency
    return None


def _expected_gap(frequency: str) -> int:
    mapping = {
        "weekly": 7,
        "biweekly": 14,
        "monthly": 30,
        "quarterly": 91,
        "yearly": 365,
    }
    return mapping[frequency]


def _annualize(amount: Decimal, frequency: str) -> Decimal:
    multipliers = {
        "weekly": 52,
        "biweekly": 26,
        "monthly": 12,
        "quarterly": 4,
        "yearly": 1,
    }
    return (amount * Decimal(multipliers[frequency])).quantize(Decimal("0.01"))


def classify_recurring(merchant: str, category: str | None) -> tuple[str, str, str, bool]:
    """Return (kind, commitment_type, display_label, essential)."""
    cat = (category or "").strip().casefold()
    merch = (merchant or "").casefold()

    if cat in HOUSING_CATEGORIES or "housing" in cat:
        commitment_type = "housing"
    elif cat in UTILITY_CATEGORIES:
        commitment_type = "utility"
    elif cat in TRANSIT_CATEGORIES:
        commitment_type = "transit"
    elif cat in INSURANCE_CATEGORIES:
        commitment_type = "insurance"
    elif cat in LOAN_CATEGORIES:
        commitment_type = "loan"
    elif cat in SUBSCRIPTION_CATEGORIES:
        commitment_type = "subscription"
    else:
        commitment_type = "other"
        for name, pattern in _MERCHANT_RULES:
            if pattern.search(merch):
                commitment_type = name
                break

    kind, label, essential = COMMITMENT_COPY[commitment_type]
    return kind, commitment_type, label, essential


def is_subscription(item: dict) -> bool:
    return item.get("kind") == "subscription"


def subscription_items(findings: list[dict]) -> list[dict]:
    return [item for item in findings if is_subscription(item)]


def commitment_items(findings: list[dict]) -> list[dict]:
    return [item for item in findings if not is_subscription(item)]


def detect_subscriptions(transactions: list[SimpleTransaction]) -> list[dict]:
    groups: dict[str, list[SimpleTransaction]] = defaultdict(list)
    display_name: dict[str, str] = {}

    for item in transactions:
        if item.amount >= ZERO:
            continue
        key = normalize_merchant(item.merchant)
        if not key:
            continue
        groups[key].append(item)
        display_name.setdefault(key, item.merchant)

    findings: list[dict] = []
    for key, items in groups.items():
        if len(items) < MIN_OCCURRENCES:
            continue

        items = sorted(items, key=lambda row: (row.date, row.id))
        amounts = [abs(row.amount) for row in items]
        median_amount = _median_decimal(amounts)
        if median_amount <= ZERO:
            continue

        similar = [
            row
            for row in items
            if abs(abs(row.amount) - median_amount) / median_amount <= AMOUNT_TOLERANCE
        ]
        if len(similar) < MIN_OCCURRENCES:
            continue

        categories = {(row.category or "").casefold() for row in similar if row.category}
        if categories and categories <= SKIP_CATEGORIES:
            continue

        similar_amounts = [abs(row.amount) for row in similar]
        mean_amount = sum(similar_amounts, ZERO) / Decimal(len(similar_amounts))
        if mean_amount > ZERO:
            variance = sum(((amount - mean_amount) ** 2 for amount in similar_amounts), ZERO) / Decimal(
                len(similar_amounts)
            )
            cv = variance.sqrt() / mean_amount
            if cv > MAX_AMOUNT_CV:
                continue

        similar = sorted(similar, key=lambda row: (row.date, row.id))
        gaps = [(similar[index].date - similar[index - 1].date).days for index in range(1, len(similar))]
        positive_gaps = [gap for gap in gaps if gap > 0]
        if len(positive_gaps) < 2:
            continue

        median_gap = float(median(positive_gaps))
        frequency = _classify_cadence(median_gap)
        if frequency is None:
            continue

        expected = _expected_gap(frequency)
        close = [
            gap
            for gap in positive_gaps
            if expected * 0.6 <= gap <= expected * 1.4
        ]
        if len(close) < 2:
            continue

        occurrences = len(similar)
        cadence_score = len(close) / len(positive_gaps)
        confidence = min(
            Decimal("0.95"),
            Decimal("0.42")
            + Decimal("0.08") * Decimal(occurrences)
            + Decimal("0.25") * Decimal(str(cadence_score)),
        )
        annualized = _annualize(median_amount, frequency)
        categories_present = [row.category for row in similar if row.category]
        category = None
        if categories_present:
            category = max(set(categories_present), key=categories_present.count)
        kind, commitment_type, display_label, essential = classify_recurring(
            display_name[key],
            category,
        )
        findings.append(
            {
                "merchant": display_name[key],
                "normalizedMerchant": key,
                "category": category,
                "kind": kind,
                "commitmentType": commitment_type,
                "displayLabel": display_label,
                "essential": essential,
                "averageAmount": as_money(median_amount),
                "frequency": frequency,
                "occurrences": occurrences,
                "annualizedCost": as_money(annualized),
                "confidence": as_ratio(confidence),
                "lastSeen": similar[-1].date.isoformat(),
                "transactionIds": [str(row.id) for row in similar],
            }
        )

    findings.sort(key=lambda item: item["annualizedCost"] or 0, reverse=True)
    return findings


def transactions_from_db(db: Session) -> list[SimpleTransaction]:
    rows = db.scalars(
        select(Transaction).order_by(Transaction.transaction_date, Transaction.id)
    ).all()
    return [
        SimpleTransaction(
            id=row.id,
            date=row.transaction_date,
            merchant=row.merchant,
            amount=Decimal(row.amount),
            category=row.category,
        )
        for row in rows
    ]


def detect_subscriptions_from_db(db: Session) -> list[dict]:
    return detect_subscriptions(transactions_from_db(db))


def monthly_recurring_total(findings: list[dict]) -> Decimal:
    total = ZERO
    for item in findings:
        annualized = Decimal(str(item.get("annualizedCost") or 0))
        total += (annualized / Decimal("12")).quantize(Decimal("0.01"))
    return total


def monthly_subscription_total(findings: list[dict]) -> Decimal:
    return monthly_recurring_total(subscription_items(findings))


def monthly_commitment_total(findings: list[dict]) -> Decimal:
    return monthly_recurring_total(commitment_items(findings))


def subscription_facts(db: Session) -> list[dict]:
    return json_safe(detect_subscriptions_from_db(db))
