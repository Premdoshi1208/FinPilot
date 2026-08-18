from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.services.transaction_import import (
    CsvImportError,
    build_fingerprint,
    import_transactions_from_csv,
    parse_amount,
    parse_mapping,
    parse_transaction_date,
)


def test_parse_amount_formats() -> None:
    assert parse_amount("123.45") == Decimal("123.45")
    assert parse_amount("-123.45") == Decimal("-123.45")
    assert parse_amount("$123.45") == Decimal("123.45")
    assert parse_amount("-$123.45") == Decimal("-123.45")
    assert parse_amount("1,234.56") == Decimal("1234.56")
    assert parse_amount("$1,234.56") == Decimal("1234.56")
    assert parse_amount("($123.45)") == Decimal("-123.45")


def test_parse_amount_rejects_invalid() -> None:
    with pytest.raises(ValueError):
        parse_amount("not-a-number")
    with pytest.raises(ValueError):
        parse_amount("")


def test_parse_dates() -> None:
    assert parse_transaction_date("2024-03-01") == date(2024, 3, 1)
    assert parse_transaction_date("03/05/2024") == date(2024, 3, 5)
    assert parse_transaction_date("03/08/24") == date(2024, 3, 8)
    assert parse_transaction_date("2024/03/12") == date(2024, 3, 12)


def test_fingerprint_is_stable() -> None:
    first = build_fingerprint(date(2024, 3, 1), "Acme Coffee", Decimal("-4.50"), "Checking")
    second = build_fingerprint(date(2024, 3, 1), "acme coffee", Decimal("-4.50"), "checking")
    assert first == second


def test_parse_mapping_requires_core_fields() -> None:
    with pytest.raises(CsvImportError):
        parse_mapping("{}")
    mapping = parse_mapping(
        '{"date":"Transaction Date","merchant":"Description","amount":"Amount"}'
    )
    assert mapping.date == "Transaction Date"


def test_import_and_duplicate_prevention(db) -> None:
    token = uuid4().hex[:8]
    csv = (
        "Date,Merchant,Amount,Account,Category\n"
        f"2026-08-01,TEST {token} Coffee,-4.50,Test Checking,Food\n"
        f"2026-08-02,TEST {token} Payroll,2500.00,Test Checking,Income\n"
    ).encode("utf-8")
    mapping = parse_mapping(
        '{"date":"Date","merchant":"Merchant","amount":"Amount","account":"Account","category":"Category"}'
    )
    first = import_transactions_from_csv(db, csv, mapping)
    db.flush()
    assert first.imported == 2
    assert first.failed == 0
    second = import_transactions_from_csv(db, csv, mapping)
    assert second.imported == 0
    assert second.skipped_duplicates == 2
