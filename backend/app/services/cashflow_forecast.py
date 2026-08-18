"""Deterministic cash-flow history and short-horizon forecast.

Forecasts are produced only when at least two months of history exist.
Points are labeled historical vs forecast. If no supplied account balance
exists, historical points are cumulative net cash flow starting at zero —
not an inferred bank balance.
"""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.services.balances import account_balance_snapshot
from app.services.financial_engine import calculate_cash_flow_history
from app.services.money import ZERO, as_money


def _month_end(value: date) -> date:
    return value.replace(day=monthrange(value.year, value.month)[1])


def latest_contiguous_year_months(periods: list[str]) -> list[str]:
    """Keep the most recent run of consecutive YYYY-MM periods; do not bridge gaps."""
    if not periods:
        return []
    run = [periods[-1]]
    for period in reversed(periods[:-1]):
        later_y, later_m = (int(part) for part in run[0].split("-")[:2])
        earlier_y, earlier_m = (int(part) for part in period.split("-")[:2])
        if (later_y - earlier_y) * 12 + (later_m - earlier_m) == 1:
            run.insert(0, period)
        else:
            break
    return run


def latest_contiguous_history(history: list[dict]) -> list[dict]:
    """Keep the most recent run of consecutive months; do not bridge multi-year gaps."""
    if not history:
        return []
    periods = [row["month"].strftime("%Y-%m") for row in history]
    keep = set(latest_contiguous_year_months(periods))
    return [row for row in history if row["month"].strftime("%Y-%m") in keep]


def forecast_horizon_points(
    history: list[dict],
    start_balance: Decimal,
    today: date | None = None,
) -> list[dict]:
    if len(history) < 2:
        return []

    today = today or date.today()
    recent = history[-3:]
    avg_net = sum((Decimal(str(row["net_cash_flow"])) for row in recent), ZERO) / Decimal(
        len(recent)
    )
    daily = (avg_net / Decimal("30")).quantize(Decimal("0.0001"))

    points = []
    for days in (30, 60, 90):
        future = today + timedelta(days=days)
        projected = (start_balance + daily * Decimal(days)).quantize(Decimal("0.01"))
        points.append(
            {
                "date": future.isoformat(),
                "balance": as_money(projected) or 0.0,
                "forecast": True,
            }
        )
    return points


def build_cash_flow_series(db: Session, today: date | None = None) -> list[dict]:
    today = today or date.today()
    history = latest_contiguous_history(calculate_cash_flow_history(db, months=12))
    if not history:
        return []

    snapshot = account_balance_snapshot(db)
    known_balance = snapshot["cash_available"]
    points: list[dict] = []

    if known_balance is not None:
        running = Decimal(str(known_balance))
        reconstructed: list[tuple[dict, Decimal]] = []
        for row in reversed(history):
            reconstructed.append((row, running))
            running = running - Decimal(str(row["net_cash_flow"]))
        reconstructed.reverse()
        for row, balance in reconstructed:
            points.append(
                {
                    "date": _month_end(row["month"]).isoformat(),
                    "balance": as_money(balance) or 0.0,
                    "forecast": False,
                }
            )
        start_balance = Decimal(str(known_balance))
    else:
        running = ZERO
        for row in history:
            running += Decimal(str(row["net_cash_flow"]))
            points.append(
                {
                    "date": _month_end(row["month"]).isoformat(),
                    "balance": as_money(running) or 0.0,
                    "forecast": False,
                }
            )
        start_balance = running

    forecast = forecast_horizon_points(history, start_balance, today=today)
    if forecast and points:
        connector = dict(points[-1])
        connector["forecast"] = True
        points.append(connector)
        points.extend(forecast)
    return points


def forecast_summary(db: Session, today: date | None = None) -> dict | None:
    series = build_cash_flow_series(db, today=today)
    forecast_points = [point for point in series if point.get("forecast")]
    historical = [point for point in series if not point.get("forecast")]
    if len(historical) < 2 or not forecast_points:
        return None
    return {
        "historicalPoints": historical,
        "forecastPoints": [point for point in forecast_points if point not in historical],
        "day30": next((point for point in forecast_points if point["date"] >= (today or date.today()).isoformat()), None),
        "insufficient": False,
    }
