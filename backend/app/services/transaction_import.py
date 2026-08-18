"""Deterministic CSV parsing, validation, and persistence.

No LLM. Invalid dates and amounts are rejected rather than guessed.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.agent import AgentEvent, AgentRun
from app.models.insight import FinancialInsight
from app.models.transaction import Transaction
from app.schemas.transaction import (
    CsvColumnMapping,
    TransactionImportError,
    TransactionImportResult,
)

ImportMode = Literal["append", "replace"]
ALLOWED_IMPORT_MODES = {"append", "replace"}

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%Y/%m/%d")
AMOUNT_PATTERN = re.compile(r"^\d+(\.\d+)?$")
REQUIRED_MAPPING_FIELDS = ("date", "merchant", "amount")


class CsvImportError(ValueError):
    """Raised when the file or mapping cannot be processed at all."""


def parse_import_mode(raw: str | None) -> ImportMode:
    value = (raw or "append").strip().casefold()
    if not value:
        value = "append"
    if value not in ALLOWED_IMPORT_MODES:
        raise CsvImportError("mode must be append or replace")
    return value  # type: ignore[return-value]


def parse_mapping(raw: str) -> CsvColumnMapping:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise CsvImportError("mapping must be valid JSON") from exc

    if not isinstance(payload, dict):
        raise CsvImportError("mapping must be a JSON object")

    cleaned: dict[str, Any] = {}
    for key, value in payload.items():
        if value is None:
            cleaned[key] = None
            continue
        if not isinstance(value, str):
            raise CsvImportError(f"mapping.{key} must be a string")
        trimmed = value.strip()
        cleaned[key] = trimmed or None

    try:
        mapping = CsvColumnMapping.model_validate(cleaned)
    except Exception as exc:
        raise CsvImportError("mapping must include date, merchant, and amount") from exc

    if not mapping.date or not mapping.merchant or not mapping.amount:
        raise CsvImportError("mapping must include date, merchant, and amount")

    return mapping


def parse_transaction_date(raw: str) -> date:
    value = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Invalid transaction date: {raw}")


def parse_amount(raw: str) -> Decimal:
    original = raw.strip()
    if not original:
        raise ValueError("Invalid amount: empty value")

    text = original
    negative = False

    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()

    text = text.replace("$", "").replace(",", "").replace(" ", "")

    if text.startswith("+"):
        text = text[1:]
    elif text.startswith("-"):
        negative = True
        text = text[1:]

    if not AMOUNT_PATTERN.fullmatch(text):
        raise ValueError(f"Invalid amount: {original}")

    try:
        amount = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid amount: {original}") from exc

    return -amount if negative else amount


def normalize_label(raw: str | None) -> str | None:
    if raw is None:
        return None
    value = " ".join(raw.split())
    return value or None


def build_fingerprint(
    transaction_date: date,
    merchant: str,
    amount: Decimal,
    account_name: str | None,
) -> str:
    payload = "|".join(
        [
            transaction_date.isoformat(),
            merchant.casefold(),
            format(amount, "f"),
            (account_name or "").casefold(),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _transaction_type(amount: Decimal) -> str | None:
    if amount > 0:
        return "inflow"
    if amount < 0:
        return "outflow"
    return None


def _read_csv_rows(content: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvImportError("CSV must be valid UTF-8") from exc

    if not text.strip():
        raise CsvImportError("CSV file is empty")

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise CsvImportError("CSV header row is missing")

    headers = [header.strip() if header else "" for header in reader.fieldnames]
    if not any(headers):
        raise CsvImportError("CSV header row is missing")

    rows: list[dict[str, str]] = []
    for raw_row in reader:
        rows.append({(key or "").strip(): value for key, value in raw_row.items()})
    return headers, rows


def _validate_mapping_columns(mapping: CsvColumnMapping, headers: list[str]) -> None:
    header_set = set(headers)
    for field in REQUIRED_MAPPING_FIELDS:
        column = getattr(mapping, field)
        if column not in header_set:
            raise CsvImportError(f"mapped column not found in CSV: {column}")

    for field in ("account", "category", "description"):
        column = getattr(mapping, field)
        if column and column not in header_set:
            raise CsvImportError(f"mapped column not found in CSV: {column}")


def _cell(row: dict[str, str], column: str | None) -> str:
    if not column:
        return ""
    return (row.get(column) or "").strip()


def _is_empty_row(row: dict[str, str], mapping: CsvColumnMapping) -> bool:
    columns = [
        mapping.date,
        mapping.merchant,
        mapping.amount,
        mapping.account,
        mapping.category,
        mapping.description,
    ]
    return all(not _cell(row, column) for column in columns if column)


def _get_or_create_account(
    db: Session,
    name: str,
    cache: dict[str, Account],
) -> Account:
    key = name.casefold()
    cached = cache.get(key)
    if cached is not None:
        return cached

    existing = db.scalar(
        select(Account).where(func.lower(Account.name) == key).order_by(Account.id)
    )
    if existing is not None:
        cache[key] = existing
        return existing

    account = Account(name=name, currency="USD")
    db.add(account)
    db.flush()
    cache[key] = account
    return account


@dataclass
class PreparedTransaction:
    transaction_date: date
    merchant: str
    amount: Decimal
    account_name: str | None
    category: str | None
    description: str | None
    fingerprint: str


@dataclass
class CsvImportPlan:
    rows: list[PreparedTransaction] = field(default_factory=list)
    skipped_duplicates: int = 0
    errors: list[TransactionImportError] = field(default_factory=list)


def prepare_csv_import(content: bytes, mapping: CsvColumnMapping) -> CsvImportPlan:
    """Parse and validate the CSV without touching the database."""
    headers, rows = _read_csv_rows(content)
    _validate_mapping_columns(mapping, headers)

    plan = CsvImportPlan()
    seen_in_file: set[str] = set()

    for offset, row in enumerate(rows, start=2):
        if _is_empty_row(row, mapping):
            continue

        try:
            raw_date = _cell(row, mapping.date)
            raw_merchant = _cell(row, mapping.merchant)
            raw_amount = _cell(row, mapping.amount)
            if not raw_date:
                raise ValueError("Missing transaction date")
            if not raw_merchant:
                raise ValueError("Missing merchant")
            if not raw_amount:
                raise ValueError("Missing amount")

            transaction_date = parse_transaction_date(raw_date)
            merchant = normalize_label(raw_merchant) or ""
            if not merchant:
                raise ValueError("Missing merchant")
            amount = parse_amount(raw_amount)
            account_name = normalize_label(_cell(row, mapping.account)) if mapping.account else None
            category = normalize_label(_cell(row, mapping.category)) if mapping.category else None
            description = (
                normalize_label(_cell(row, mapping.description)) if mapping.description else None
            )
        except ValueError as exc:
            plan.errors.append(TransactionImportError(row=offset, message=str(exc)))
            continue

        fingerprint = build_fingerprint(transaction_date, merchant, amount, account_name)
        if fingerprint in seen_in_file:
            plan.skipped_duplicates += 1
            continue
        seen_in_file.add(fingerprint)
        plan.rows.append(
            PreparedTransaction(
                transaction_date=transaction_date,
                merchant=merchant,
                amount=amount,
                account_name=account_name,
                category=category,
                description=description,
                fingerprint=fingerprint,
            )
        )

    return plan


def _count(db: Session, model: type) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def _clear_replaced_dataset(
    db: Session,
    *,
    keep_account_keys: set[str],
    preserve_balances: bool,
) -> dict[str, int]:
    removed_transactions = _count(db, Transaction)
    cleared_insights = _count(db, FinancialInsight)
    cleared_agent_runs = _count(db, AgentRun)
    cleared_agent_events = _count(db, AgentEvent)

    db.execute(delete(AgentEvent))
    db.execute(delete(AgentRun))
    db.execute(delete(FinancialInsight))
    db.execute(delete(Transaction))
    db.flush()

    accounts = db.scalars(select(Account).order_by(Account.id)).all()
    removed_accounts = 0
    kept_keys: set[str] = set()
    stale_ids: list[int] = []
    for account in accounts:
        key = account.name.casefold()
        if key in keep_account_keys and key not in kept_keys:
            kept_keys.add(key)
            if not preserve_balances:
                account.current_balance = None
                account.available_balance = None
                account.balance_as_of = None
            continue
        stale_ids.append(account.id)
        removed_accounts += 1

    if stale_ids:
        db.execute(delete(Account).where(Account.id.in_(stale_ids)))
    db.flush()
    db.expire_all()

    return {
        "removed_transactions": removed_transactions,
        "removed_accounts": removed_accounts,
        "cleared_insights": cleared_insights,
        "cleared_agent_runs": cleared_agent_runs,
        "cleared_agent_events": cleared_agent_events,
    }


def apply_csv_import(
    db: Session,
    plan: CsvImportPlan,
    *,
    mode: ImportMode = "append",
    preserve_balances: bool = False,
) -> TransactionImportResult:
    removed = {
        "removed_transactions": 0,
        "removed_accounts": 0,
        "cleared_insights": 0,
        "cleared_agent_runs": 0,
        "cleared_agent_events": 0,
    }
    if mode == "replace":
        keep_account_keys = {
            row.account_name.casefold()
            for row in plan.rows
            if row.account_name
        }
        removed = _clear_replaced_dataset(
            db,
            keep_account_keys=keep_account_keys,
            preserve_balances=preserve_balances,
        )

    fingerprints = [row.fingerprint for row in plan.rows]
    existing: set[str] = set()
    if mode == "append" and fingerprints:
        existing = set(
            db.scalars(
                select(Transaction.fingerprint).where(Transaction.fingerprint.in_(fingerprints))
            ).all()
        )

    imported = 0
    skipped_duplicates = plan.skipped_duplicates
    account_cache: dict[str, Account] = {}

    for row in plan.rows:
        if row.fingerprint in existing:
            skipped_duplicates += 1
            continue
        account = None
        if row.account_name:
            account = _get_or_create_account(db, row.account_name, account_cache)
        db.add(
            Transaction(
                account_id=account.id if account is not None else None,
                transaction_date=row.transaction_date,
                merchant=row.merchant,
                description=row.description,
                amount=row.amount,
                category=row.category,
                transaction_type=_transaction_type(row.amount),
                status="posted",
                source="csv",
                fingerprint=row.fingerprint,
            )
        )
        existing.add(row.fingerprint)
        imported += 1

    db.flush()
    return TransactionImportResult(
        imported=imported,
        skipped_duplicates=skipped_duplicates,
        failed=len(plan.errors),
        errors=plan.errors,
        mode=mode,
        removed_transactions=removed["removed_transactions"],
        removed_accounts=removed["removed_accounts"],
        cleared_insights=removed["cleared_insights"],
        cleared_agent_runs=removed["cleared_agent_runs"],
        cleared_agent_events=removed["cleared_agent_events"],
    )


def import_transactions_from_csv(
    db: Session,
    content: bytes,
    mapping: CsvColumnMapping,
    *,
    mode: str = "append",
    preserve_balances: bool = False,
) -> TransactionImportResult:
    import_mode = parse_import_mode(mode)
    plan = prepare_csv_import(content, mapping)
    if import_mode == "replace":
        if plan.errors:
            first = plan.errors[0]
            raise CsvImportError(
                f"CSV validation failed at row {first.row}: {first.message}. "
                "Existing financial data was not changed."
            )
        if not plan.rows:
            raise CsvImportError(
                "CSV contains no valid transactions. Existing financial data was not changed."
            )
        preserve_balances = bool(preserve_balances)
    else:
        preserve_balances = False

    return apply_csv_import(
        db,
        plan,
        mode=import_mode,
        preserve_balances=preserve_balances,
    )
