from datetime import date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select

from app.models.account import Account
from app.models.agent import AgentEvent, AgentRun
from app.models.insight import FinancialInsight
from app.models.transaction import Transaction
from app.services.transaction_import import (
    CsvImportError,
    build_fingerprint,
    import_transactions_from_csv,
    parse_import_mode,
    parse_mapping,
)


MAPPING = parse_mapping(
    '{"date":"Date","merchant":"Merchant","amount":"Amount","account":"Account","category":"Category"}'
)


def _csv(rows: list[str]) -> bytes:
    return ("Date,Merchant,Amount,Account,Category\n" + "\n".join(rows) + "\n").encode("utf-8")


def _tx(**kwargs) -> Transaction:
    defaults = {"status": "posted", "source": "test"}
    defaults.update(kwargs)
    return Transaction(**defaults)


def _account(db, name: str, **balances) -> Account:
    account = Account(name=name, currency="USD", **balances)
    db.add(account)
    db.flush()
    return account


def test_parse_import_mode_defaults_and_rejects() -> None:
    assert parse_import_mode(None) == "append"
    assert parse_import_mode("") == "append"
    assert parse_import_mode("REPLACE") == "replace"
    try:
        parse_import_mode("drop")
        raise AssertionError("expected CsvImportError")
    except CsvImportError:
        pass


def test_append_keeps_old_data_and_skips_duplicates(db) -> None:
    token = uuid4().hex[:8]
    old_merchant = f"OLD {token} Coffee"
    new_merchant = f"NEW {token} Payroll"
    db.add(
        _tx(
            transaction_date=date(2097, 1, 1),
            merchant=old_merchant,
            amount=Decimal("-4.50"),
            category="Food",
            fingerprint=build_fingerprint(
                date(2097, 1, 1), old_merchant, Decimal("-4.50"), "Test Checking"
            ),
        )
    )
    db.flush()
    csv = _csv(
        [
            f"2097-01-01,{old_merchant},-4.50,Test Checking,Food",
            f"2097-01-02,{new_merchant},2500.00,Test Checking,Income",
        ]
    )
    result = import_transactions_from_csv(db, csv, MAPPING, mode="append")
    db.flush()
    merchants = set(
        db.scalars(select(Transaction.merchant).where(Transaction.merchant.in_([old_merchant, new_merchant]))).all()
    )
    assert result.mode == "append"
    assert result.imported == 1
    assert result.skipped_duplicates == 1
    assert result.removed_transactions == 0
    assert old_merchant in merchants
    assert new_merchant in merchants


def test_replace_removes_old_transactions_accounts_and_derived_data(db) -> None:
    token = uuid4().hex[:8]
    everyday = _account(db, f"Everyday Checking {token}")
    test_checking = _account(db, f"Test Checking {token}")
    test_savings = _account(db, f"Test Savings {token}")
    old_merchant = f"OLD {token} Cafe"
    db.add_all(
        [
            _tx(
                account_id=everyday.id,
                transaction_date=date(2097, 2, 1),
                merchant=old_merchant,
                amount=Decimal("-9.00"),
                fingerprint=f"old-{token}-1",
            ),
            _tx(
                account_id=test_checking.id,
                transaction_date=date(2097, 2, 2),
                merchant=f"OLD {token} Market",
                amount=Decimal("-12.00"),
                fingerprint=f"old-{token}-2",
            ),
        ]
    )
    insight = FinancialInsight(
        severity="info",
        category="spending",
        title=f"OLD insight {token}",
        description="stale",
        source_agent="spending",
        evidence_json=[],
    )
    run = AgentRun(status="completed")
    db.add_all([insight, run])
    db.flush()
    db.add(AgentEvent(run_id=run.id, agent="spending", status="completed", message="stale"))
    db.flush()

    primary = f"Primary Checking {token}"
    new_merchant = f"NEW {token} Payroll"
    csv = _csv([f"2097-03-01,{new_merchant},6200.00,{primary},Income"])
    result = import_transactions_from_csv(db, csv, MAPPING, mode="replace", preserve_balances=False)
    db.flush()

    assert result.mode == "replace"
    assert result.imported == 1
    assert result.removed_transactions >= 2
    assert result.removed_accounts >= 3
    assert result.cleared_insights >= 1
    assert result.cleared_agent_runs >= 1
    assert result.cleared_agent_events >= 1
    assert db.scalar(select(func.count(Transaction.id)).where(Transaction.merchant == old_merchant)) == 0
    assert db.scalar(select(func.count(Transaction.id)).where(Transaction.merchant == new_merchant)) == 1
    names = set(db.scalars(select(Account.name).where(Account.name.in_([everyday.name, test_checking.name, test_savings.name, primary]))).all())
    assert names == {primary}
    assert db.scalar(select(func.count(FinancialInsight.id)).where(FinancialInsight.title == insight.title)) == 0
    assert db.get(AgentRun, run.id) is None


def test_replace_validation_failure_preserves_old_dataset(db) -> None:
    token = uuid4().hex[:8]
    merchant = f"KEEP {token} Coffee"
    db.add(
        _tx(
            transaction_date=date(2097, 4, 1),
            merchant=merchant,
            amount=Decimal("-4.50"),
            fingerprint=f"keep-{token}",
        )
    )
    db.flush()
    csv = _csv([f"2097-04-02,NEW {token} Bad,not-a-number,Primary Checking,Food"])
    try:
        import_transactions_from_csv(db, csv, MAPPING, mode="replace")
        raise AssertionError("expected validation error")
    except CsvImportError as exc:
        assert "not changed" in str(exc).casefold() or "validation" in str(exc).casefold()
    db.flush()
    assert db.scalar(select(func.count(Transaction.id)).where(Transaction.merchant == merchant)) == 1


def test_preserve_balances_false_resets_matching_account(db) -> None:
    token = uuid4().hex[:8]
    name = f"Primary Checking {token}"
    account = _account(
        db,
        name,
        current_balance=Decimal("5000.00"),
        available_balance=Decimal("4800.00"),
        balance_as_of=date(2097, 5, 1),
    )
    db.add(
        _tx(
            account_id=account.id,
            transaction_date=date(2097, 5, 2),
            merchant=f"OLD {token} Rent",
            amount=Decimal("-2100.00"),
            fingerprint=f"old-bal-{token}",
        )
    )
    db.flush()
    csv = _csv([f"2097-05-03,NEW {token} Payroll,6200.00,{name},Income"])
    import_transactions_from_csv(db, csv, MAPPING, mode="replace", preserve_balances=False)
    db.flush()
    kept = db.scalar(select(Account).where(Account.name == name))
    assert kept is not None
    assert kept.current_balance is None
    assert kept.available_balance is None
    assert kept.balance_as_of is None


def test_preserve_balances_true_keeps_matching_names_only(db) -> None:
    token = uuid4().hex[:8]
    primary_name = f"Primary Checking {token}"
    leftover_name = f"Everyday Checking {token}"
    primary = _account(
        db,
        primary_name,
        current_balance=Decimal("5000.00"),
        available_balance=Decimal("4800.00"),
        balance_as_of=date(2097, 6, 1),
    )
    leftover = _account(
        db,
        leftover_name,
        current_balance=Decimal("100.00"),
        available_balance=Decimal("100.00"),
        balance_as_of=date(2097, 6, 1),
    )
    db.add(
        _tx(
            account_id=leftover.id,
            transaction_date=date(2097, 6, 2),
            merchant=f"OLD {token} Coffee",
            amount=Decimal("-4.50"),
            fingerprint=f"old-left-{token}",
        )
    )
    db.flush()
    csv = _csv([f"2097-06-03,NEW {token} Payroll,6200.00,{primary_name},Income"])
    import_transactions_from_csv(db, csv, MAPPING, mode="replace", preserve_balances=True)
    db.flush()
    kept = db.scalar(select(Account).where(Account.name == primary_name))
    gone = db.scalar(select(Account).where(Account.name == leftover_name))
    assert gone is None
    assert kept is not None
    assert kept.id == primary.id
    assert kept.current_balance == Decimal("5000.0000")
    assert kept.available_balance == Decimal("4800.0000")
    assert kept.balance_as_of == date(2097, 6, 1)
