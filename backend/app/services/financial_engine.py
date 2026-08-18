from calendar import monthrange
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.services.money import as_calendar_date


ZERO = Decimal("0.00")


def get_month_bounds(target_date: date | None = None) -> tuple[date, date]:
    """Return the first and last date of the target month."""
    target = target_date or date.today()

    first_day = target.replace(day=1)
    last_day = target.replace(
        day=monthrange(target.year, target.month)[1]
    )

    return first_day, last_day


def resolve_reporting_month(db: Session, target_date: date | None = None) -> date:
    """Use the current month when it has activity; otherwise the latest stored month."""
    if target_date is not None:
        return target_date

    today = date.today()
    start, end = get_month_bounds(today)
    current_count = db.scalar(
        select(func.count(Transaction.id)).where(
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
    ) or 0
    if current_count > 0:
        return today

    latest = db.scalar(select(func.max(Transaction.transaction_date)))
    return latest or today


def calculate_monthly_summary(
    db: Session,
    target_date: date | None = None,
) -> dict:
    """
    Calculate deterministic financial metrics for one month.

    Sign convention:
    - positive amount = inflow
    - negative amount = outflow
    """

    start_date, end_date = get_month_bounds(resolve_reporting_month(db, target_date))

    income_stmt = select(
        func.coalesce(func.sum(Transaction.amount), 0)
    ).where(
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date,
        Transaction.amount > 0,
    )

    expense_stmt = select(
        func.coalesce(func.sum(Transaction.amount), 0)
    ).where(
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date,
        Transaction.amount < 0,
    )

    count_stmt = select(
        func.count(Transaction.id)
    ).where(
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date,
    )

    income = Decimal(db.execute(income_stmt).scalar_one())

    # Stored expenses are negative.
    # Convert them to positive for human-readable reporting.
    expense_sum = Decimal(db.execute(expense_stmt).scalar_one())
    expenses = abs(expense_sum)

    transaction_count = db.execute(count_stmt).scalar_one()

    net_cash_flow = income - expenses

    savings_rate: Decimal | None = None

    if income > ZERO:
        savings_rate = (
            net_cash_flow / income * Decimal("100")
        ).quantize(Decimal("0.01"))

    return {
        "period_start": start_date,
        "period_end": end_date,
        "income": income.quantize(Decimal("0.01")),
        "expenses": expenses.quantize(Decimal("0.01")),
        "net_cash_flow": net_cash_flow.quantize(Decimal("0.01")),
        "savings_rate": savings_rate,
        "transaction_count": transaction_count,
    }


def calculate_spending_by_category(
    db: Session,
    target_date: date | None = None,
) -> list[dict]:
    """
    Return monthly outflow grouped by category.

    Only negative transactions count as spending.
    """

    start_date, end_date = get_month_bounds(resolve_reporting_month(db, target_date))

    stmt = (
        select(
            Transaction.category,
            func.sum(Transaction.amount).label("amount"),
            func.count(Transaction.id).label("transaction_count"),
        )
        .where(
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
            Transaction.amount < 0,
        )
        .group_by(Transaction.category)
        .order_by(func.sum(Transaction.amount))
    )

    rows = db.execute(stmt).all()

    categories = []

    for category, amount, transaction_count in rows:
        spending = abs(Decimal(amount))

        categories.append(
            {
                "category": category or "Uncategorized",
                "amount": spending.quantize(Decimal("0.01")),
                "transaction_count": transaction_count,
            }
        )

    return categories


def calculate_cash_flow_history(
    db: Session,
    months: int = 6,
) -> list[dict]:
    """
    Aggregate inflows, outflows, and net cash flow by month.

    This produces historical cash-flow data.
    It does NOT invent future forecasts.
    """

    if months < 1 or months > 24:
        raise ValueError("months must be between 1 and 24")

    year_col = func.extract("year", Transaction.transaction_date)
    month_col = func.extract("month", Transaction.transaction_date)

    stmt = (
        select(
            year_col.label("year"),
            month_col.label("month"),
            func.sum(
                Transaction.amount
            ).filter(Transaction.amount > 0).label("income"),
            func.sum(
                Transaction.amount
            ).filter(Transaction.amount < 0).label("expenses"),
        )
        .group_by(year_col, month_col)
        .order_by(year_col.desc(), month_col.desc())
        .limit(months)
    )

    rows = db.execute(stmt).all()

    history = []

    for year_raw, month_raw, income_raw, expenses_raw in reversed(rows):
        income = Decimal(income_raw or ZERO)
        expenses = abs(Decimal(expenses_raw or ZERO))
        month = date(int(year_raw), int(month_raw), 1)

        history.append(
            {
                "month": as_calendar_date(month),
                "income": income.quantize(Decimal("0.01")),
                "expenses": expenses.quantize(Decimal("0.01")),
                "net_cash_flow": (income - expenses).quantize(
                    Decimal("0.01")
                ),
            }
        )

    return history