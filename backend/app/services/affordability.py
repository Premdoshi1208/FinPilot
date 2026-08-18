from __future__ import annotations

import logging
import re
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.services.balances import account_balance_snapshot
from app.services.facts import expected_month_flows
from app.services.money import ZERO, as_money


logger = logging.getLogger(__name__)
AMOUNT_RE = re.compile(
    r"(?:\$\s*)?(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
)


def extract_purchase_amount(question: str) -> Decimal | None:
    matches = AMOUNT_RE.findall(question.replace(" ", ""))
    # Prefer amounts that appear near affordability language by scanning original text.
    candidates: list[Decimal] = []
    for raw in AMOUNT_RE.findall(question):
        try:
            amount = Decimal(raw.replace(",", ""))
        except InvalidOperation:
            continue
        if amount > ZERO:
            candidates.append(amount)
    if not candidates:
        return None
    return max(candidates)


def looks_like_affordability(question: str) -> bool:
    text = question.casefold()
    return any(
        token in text
        for token in ("afford", "vacation", "purchase", "can i buy", "can i spend")
    ) and extract_purchase_amount(question) is not None


def compute_affordability(db: Session, purchase: Decimal, horizon_days: int = 30) -> dict:
    snapshot = account_balance_snapshot(db)
    cash = snapshot["cash_available"]
    flows = expected_month_flows(db)
    scale = Decimal(str(horizon_days)) / Decimal("30")
    expected_income = (flows["income"] * scale).quantize(Decimal("0.01"))
    expected_expenses = (flows["expenses"] * scale).quantize(Decimal("0.01"))

    if cash is None:
        return {
            "status": "insufficient_data",
            "reason": "No account balance has been supplied, so affordability cannot be calculated.",
            "proposedPurchase": as_money(purchase),
            "horizonDays": horizon_days,
            "expectedIncome": as_money(expected_income),
            "expectedExpenses": as_money(expected_expenses),
        }

    current = Decimal(str(cash))
    projected = (current + expected_income - expected_expenses - purchase).quantize(Decimal("0.01"))
    return {
        "status": "calculated",
        "currentBalance": as_money(current),
        "expectedIncome": as_money(expected_income),
        "expectedExpenses": as_money(expected_expenses),
        "proposedPurchase": as_money(purchase),
        "projectedBalance": as_money(projected),
        "horizonDays": horizon_days,
        "historyMonths": flows["months"],
    }
