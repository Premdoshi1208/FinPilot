from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select

from app.models.transaction import Transaction
from app.services.anomaly_detector import detect_anomalies
from app.services.health_score import calculate_health_score
from app.services.subscription_detector import SimpleTransaction


def test_flags_merchant_outlier() -> None:
    rows = [
        SimpleTransaction(
            id=index,
            date=date(2026, 1, 1) + timedelta(days=index * 10),
            merchant="Cafe",
            amount=Decimal("-6.00"),
        )
        for index in range(6)
    ]
    rows.append(
        SimpleTransaction(id=99, date=date(2026, 8, 1), merchant="Cafe", amount=Decimal("-420.00"))
    )
    findings = detect_anomalies(rows, today=date(2026, 8, 18))
    outlier = next(item for item in findings if item["type"] == "merchant_outlier")
    assert outlier["transactionDate"] == "2026-08-01"
    date_evidence = next(item for item in outlier["evidence"] if item["label"] == "Date")
    assert date_evidence["detail"] == "Aug 01, 2026"


def test_ignores_trivial_differences() -> None:
    rows = [
        SimpleTransaction(
            id=index,
            date=date(2026, 1, 1) + timedelta(days=index * 7),
            merchant="Cafe",
            amount=Decimal("-6.00"),
        )
        for index in range(6)
    ]
    rows.append(
        SimpleTransaction(id=99, date=date(2026, 8, 1), merchant="Cafe", amount=Decimal("-6.40"))
    )
    findings = detect_anomalies(rows, today=date(2026, 8, 18))
    assert findings == [] or all(item["type"] != "merchant_outlier" for item in findings)


def test_health_score_without_or_with_existing_data(db) -> None:
    count = db.scalar(select(func.count(Transaction.id))) or 0
    if count == 0:
        assert calculate_health_score(db) is None
        return
    result = calculate_health_score(db)
    assert result is None or 0 <= result["value"] <= 100


def test_health_score_with_income_and_expenses(db) -> None:
    token = uuid4().hex[:8]
    db.add_all(
        [
            Transaction(
                transaction_date=date(2099, 4, 1),
                merchant=f"TEST {token} Payroll",
                amount=Decimal("4000.00"),
                category="Income",
                status="posted",
                source="test",
                fingerprint=f"hs-{token}-1",
            ),
            Transaction(
                transaction_date=date(2099, 4, 2),
                merchant=f"TEST {token} Rent",
                amount=Decimal("-1600.00"),
                category="Housing",
                status="posted",
                source="test",
                fingerprint=f"hs-{token}-2",
            ),
        ]
    )
    db.flush()
    result = calculate_health_score(db)
    assert result is not None
    assert 0 <= result["value"] <= 100
    assert result["components"]
