from datetime import date
from decimal import Decimal
from uuid import uuid4

from app.models.transaction import Transaction
from app.services.analytics_engine import build_analytics_summary, financial_ratios


def _tx(**kwargs) -> Transaction:
    defaults = {
        "status": "posted",
        "source": "test",
    }
    defaults.update(kwargs)
    return Transaction(**defaults)


def test_analytics_ratios_are_zero_to_one(db) -> None:
    token = uuid4().hex[:8]
    db.add_all(
        [
            _tx(
                transaction_date=date(2099, 3, 1),
                merchant=f"TEST {token} Payroll",
                amount=Decimal("2000.00"),
                category="Income",
                fingerprint=f"an-{token}-1",
            ),
            _tx(
                transaction_date=date(2099, 3, 4),
                merchant=f"TEST {token} Rent",
                amount=Decimal("-1000.00"),
                category="Housing",
                fingerprint=f"an-{token}-2",
            ),
        ]
    )
    db.flush()
    ratios = financial_ratios(db, date(2099, 3, 15))
    assert ratios["savingsRate"] == 0.5
    assert ratios["expenseRatio"] == 0.5
    assert ratios["debtRatio"] is None
    assert ratios["savingsRate"] is None or 0 <= ratios["savingsRate"] <= 1


def test_analytics_summary_shape(db) -> None:
    token = uuid4().hex[:8]
    db.add(
        _tx(
            transaction_date=date(2099, 3, 8),
            merchant=f"TEST {token} Market",
            amount=Decimal("-25.00"),
            category=f"TestCat-{token}",
            fingerprint=f"an-{token}-3",
        )
    )
    db.flush()
    summary = build_analytics_summary(db)
    assert "spendingByCategory" in summary
    assert "incomeVsExpenses" in summary
    assert "spendingTrend" in summary
    assert "categoryBreakdown" in summary
    assert "ratios" in summary
    if summary["spendingByCategory"]:
        share = summary["spendingByCategory"][0]["share"]
        assert share is None or share <= 1
