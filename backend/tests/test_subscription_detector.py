from datetime import date, timedelta
from decimal import Decimal

from app.services.subscription_detector import SimpleTransaction, detect_subscriptions


def _series(merchant: str, start: date, count: int, amount: Decimal, days: int) -> list[SimpleTransaction]:
    rows = []
    current = start
    for index in range(count):
        rows.append(
            SimpleTransaction(
                id=index + 1,
                date=current,
                merchant=merchant,
                amount=amount,
            )
        )
        current += timedelta(days=days)
    return rows


def test_requires_enough_recurrence() -> None:
    rows = _series("Streamly", date(2026, 1, 3), 2, Decimal("-15.99"), 30)
    assert detect_subscriptions(rows) == []


def test_detects_monthly_subscription() -> None:
    rows = _series("Streamly", date(2026, 1, 3), 5, Decimal("-15.99"), 30)
    findings = detect_subscriptions(rows)
    assert len(findings) == 1
    item = findings[0]
    assert item["merchant"] == "Streamly"
    assert item["frequency"] == "monthly"
    assert item["occurrences"] == 5
    assert item["averageAmount"] == 15.99
    assert item["annualizedCost"] == 191.88
    assert item["confidence"] > 0.5


def test_skips_variable_grocery_category() -> None:
    rows = [
        SimpleTransaction(id=1, date=date(2026, 1, 8), merchant="Market", amount=Decimal("-128.40"), category="Groceries"),
        SimpleTransaction(id=2, date=date(2026, 2, 8), merchant="Market", amount=Decimal("-141.80"), category="Groceries"),
        SimpleTransaction(id=3, date=date(2026, 3, 8), merchant="Market", amount=Decimal("-136.22"), category="Groceries"),
        SimpleTransaction(id=4, date=date(2026, 4, 8), merchant="Market", amount=Decimal("-152.18"), category="Groceries"),
    ]
    assert detect_subscriptions(rows) == []


def test_ignores_irregular_amounts() -> None:
    rows = [
        SimpleTransaction(id=1, date=date(2026, 1, 1), merchant="Shop", amount=Decimal("-12.00")),
        SimpleTransaction(id=2, date=date(2026, 2, 1), merchant="Shop", amount=Decimal("-80.00")),
        SimpleTransaction(id=3, date=date(2026, 3, 1), merchant="Shop", amount=Decimal("-9.00")),
        SimpleTransaction(id=4, date=date(2026, 4, 1), merchant="Shop", amount=Decimal("-250.00")),
    ]
    assert detect_subscriptions(rows) == []
