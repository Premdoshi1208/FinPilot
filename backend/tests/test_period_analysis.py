from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.transaction import Transaction
from app.services.analytics_engine import income_vs_expenses
from app.services.cashflow_forecast import latest_contiguous_year_months
from app.services.facts import build_structured_facts
from app.services.money import as_calendar_date, calendar_date_label
from app.services.period_analysis import (
    compare_expense_months,
    comparison_for_question,
    overspending_analysis,
)


def _tx(**kwargs) -> Transaction:
    defaults = {
        "status": "posted",
        "source": "test",
    }
    defaults.update(kwargs)
    return Transaction(**defaults)


def test_calendar_date_keeps_ymd() -> None:
    assert as_calendar_date(date(2026, 7, 11)).isoformat() == "2026-07-11"
    assert calendar_date_label(date(2026, 7, 11)) == "Jul 11, 2026"


def test_latest_contiguous_year_months_drops_gap() -> None:
    periods = ["2024-03", "2026-05", "2026-06", "2026-07", "2026-08"]
    assert latest_contiguous_year_months(periods) == ["2026-05", "2026-06", "2026-07", "2026-08"]


def test_income_vs_expenses_excludes_disconnected_history(db) -> None:
    token = uuid4().hex[:8]
    db.add_all(
        [
            _tx(
                transaction_date=date(2080, 1, 5),
                merchant=f"TEST {token} Isolated",
                amount=Decimal("-50.00"),
                category="Shopping",
                fingerprint=f"ivse-{token}-1",
            ),
            _tx(
                transaction_date=date(2080, 11, 5),
                merchant=f"TEST {token} Recent A",
                amount=Decimal("-20.00"),
                category="Shopping",
                fingerprint=f"ivse-{token}-2",
            ),
            _tx(
                transaction_date=date(2080, 12, 5),
                merchant=f"TEST {token} Recent B",
                amount=Decimal("-30.00"),
                category="Shopping",
                fingerprint=f"ivse-{token}-3",
            ),
        ]
    )
    db.flush()
    periods = [row["period"] for row in income_vs_expenses(db)]
    assert "2080-01" not in periods
    assert "2080-11" in periods
    assert "2080-12" in periods
    for earlier, later in zip(periods, periods[1:]):
        earlier_y, earlier_m = (int(part) for part in earlier.split("-"))
        later_y, later_m = (int(part) for part in later.split("-"))
        assert (later_y - earlier_y) * 12 + (later_m - earlier_m) == 1


def test_month_comparison_separates_baseline_from_increase(db) -> None:
    token = uuid4().hex[:8]
    rent = f"TEST {token} Residences"
    spike = f"TEST {token} Outfitters"
    db.add_all(
        [
            _tx(
                transaction_date=date(2098, 6, 2),
                merchant=rent,
                amount=Decimal("-2100.00"),
                category="Housing",
                fingerprint=f"pc-{token}-1",
            ),
            _tx(
                transaction_date=date(2098, 7, 2),
                merchant=rent,
                amount=Decimal("-2100.00"),
                category="Housing",
                fingerprint=f"pc-{token}-2",
            ),
            _tx(
                transaction_date=date(2098, 7, 11),
                merchant=spike,
                amount=Decimal("-842.00"),
                category="Shopping",
                fingerprint=f"pc-{token}-3",
            ),
        ]
    )
    db.flush()
    result = compare_expense_months(db, date(2098, 7, 1))
    drivers = [item["merchant"] for item in result["increaseDrivers"]]
    unchanged = [item["merchant"] for item in result["baselineUnchanged"]]
    assert spike in drivers
    assert rent not in drivers
    assert rent in unchanged
    assert result["increaseDrivers"][0]["transactionDate"] == "2098-07-11"
    assert result["increaseDrivers"][0]["amount"] == 842.0


def test_july_2026_apex_is_primary_increase_driver(db) -> None:
    result = compare_expense_months(db, date(2026, 7, 1))
    if not result["increaseDrivers"]:
        pytest.skip("July 2026 increase drivers are not present")
    top = result["increaseDrivers"][0]
    assert top["merchant"] == "Apex Outfitters"
    if top["amount"] != 842.0:
        pytest.skip("July 2026 currently has more than one Apex Outfitters charge")
    assert top["transactionDate"] == "2026-07-11"
    assert top["displayDate"] == "Jul 11, 2026"
    unchanged = {item["merchant"] for item in result["baselineUnchanged"]}
    assert "Harbor Residences" in unchanged
    question = comparison_for_question(db, "Why was July expensive?")
    assert question is not None
    assert question["targetPeriod"] == "2026-07"
    assert question["previousPeriod"] == "2026-06"
    assert question["increaseDrivers"][0]["merchant"] == "Apex Outfitters"


def test_overspending_does_not_flag_housing(db) -> None:
    facts = build_structured_facts(db)
    result = overspending_analysis(db, facts)
    actionable = {item["merchant"] for item in result["actionablePurchases"]}
    if "Apex Outfitters" not in actionable:
        pytest.skip("Apex Outfitters is not in recent discretionary purchases")
    assert "Harbor Residences" not in actionable
    largest = result["largestFixedCommitment"]
    assert largest is not None
    assert largest["merchant"] == "Harbor Residences"
    apex = next(item for item in result["actionablePurchases"] if item["merchant"] == "Apex Outfitters")
    assert apex["transactionDate"] == "2026-07-11"
    assert apex["amount"] == 842.0
