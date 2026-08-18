from datetime import date, datetime
from decimal import Decimal
from typing import Any


ZERO = Decimal("0.00")


def as_money(value: Decimal | float | int | None) -> float | None:
    if value is None:
        return None
    quantized = Decimal(str(value)).quantize(Decimal("0.01"))
    return float(quantized)


def as_ratio(value: Decimal | float | int | None) -> float | None:
    """Normalize a 0–1 ratio for the frontend percent formatter."""
    if value is None:
        return None
    quantized = Decimal(str(value)).quantize(Decimal("0.0001"))
    return float(quantized)


def percent_to_ratio(value: Decimal | float | int | None) -> float | None:
    if value is None:
        return None
    return as_ratio(Decimal(str(value)) / Decimal("100"))


def format_usd(value: Decimal | float | int | None) -> str:
    if value is None:
        return "Unavailable"
    amount = Decimal(str(value)).quantize(Decimal("0.01"))
    return f"${amount:,.2f}"


def as_calendar_date(value: date | datetime) -> date:
    """Return Y-M-D from a DATE or datetime without timezone conversion."""
    return date(value.year, value.month, value.day)


def calendar_date_label(value: date | datetime) -> str:
    return as_calendar_date(value).strftime("%b %d, %Y")


def iso_date(value: date | datetime | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value.isoformat()


def json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value
