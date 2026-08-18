from datetime import date
from decimal import Decimal
from uuid import uuid4

from app.models.transaction import Transaction
from app.services.financial_engine import calculate_monthly_summary, calculate_spending_by_category


def test_monthly_summary_sign_convention(db) -> None:
    token = uuid4().hex[:8]
    month = date(2099, 1, 15)
    db.add_all(
        [
            Transaction(
                transaction_date=date(2099, 1, 1),
                merchant=f"TEST {token} Payroll",
                amount=Decimal("3000.00"),
                category="Income",
                status="posted",
                source="test",
                fingerprint=f"fin-{token}-1",
            ),
            Transaction(
                transaction_date=date(2099, 1, 2),
                merchant=f"TEST {token} Grocer",
                amount=Decimal("-500.00"),
                category="Groceries",
                status="posted",
                source="test",
                fingerprint=f"fin-{token}-2",
            ),
        ]
    )
    db.flush()
    summary = calculate_monthly_summary(db, month)
    assert summary["income"] == Decimal("3000.00")
    assert summary["expenses"] == Decimal("500.00")
    assert summary["net_cash_flow"] == Decimal("2500.00")
    assert summary["savings_rate"] == Decimal("83.33")
    assert summary["transaction_count"] == 2


def test_spending_by_category_uses_outflows_only(db) -> None:
    token = uuid4().hex[:8]
    category = f"TestFood-{token}"
    db.add_all(
        [
            Transaction(
                transaction_date=date(2099, 2, 1),
                merchant=f"TEST {token} Payroll",
                amount=Decimal("1000.00"),
                category="Income",
                status="posted",
                source="test",
                fingerprint=f"cat-{token}-1",
            ),
            Transaction(
                transaction_date=date(2099, 2, 3),
                merchant=f"TEST {token} Cafe",
                amount=Decimal("-40.00"),
                category=category,
                status="posted",
                source="test",
                fingerprint=f"cat-{token}-2",
            ),
        ]
    )
    db.flush()
    rows = calculate_spending_by_category(db, date(2099, 2, 15))
    match = next(item for item in rows if item["category"] == category)
    assert match["amount"] == Decimal("40.00")
    assert match["transaction_count"] == 1
    assert all(item["category"] != "Income" for item in rows)
