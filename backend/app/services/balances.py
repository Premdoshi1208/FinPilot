from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.account import Account
from app.services.money import ZERO, as_money, iso_date


def account_balance_snapshot(db: Session) -> dict:
    """Return net worth and cash available only from user-supplied balances.

    Transaction history is never used to invent a current balance.
    """

    accounts = db.scalars(select(Account).order_by(Account.id)).all()
    current_values = [row.current_balance for row in accounts if row.current_balance is not None]
    available_values = [
        row.available_balance if row.available_balance is not None else row.current_balance
        for row in accounts
        if row.available_balance is not None or row.current_balance is not None
    ]
    as_of_dates = [row.balance_as_of for row in accounts if row.balance_as_of is not None]

    net_worth = sum(current_values, ZERO) if current_values else None
    cash_available = sum(available_values, ZERO) if available_values else None
    as_of = max(as_of_dates) if as_of_dates else date.today()

    currency = next((row.currency for row in accounts if row.currency), "USD")

    return {
        "net_worth": as_money(net_worth),
        "cash_available": as_money(cash_available),
        "as_of": iso_date(as_of),
        "currency": currency,
        "accounts_with_balance": len(current_values),
    }
