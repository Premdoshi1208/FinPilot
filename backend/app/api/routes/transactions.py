from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.models.transaction import Transaction
from app.schemas.transaction import PaginatedTransactions, TransactionRead
from app.services.serializers import transaction_to_read

router = APIRouter(prefix="/v1/transactions", tags=["transactions"])

MAX_PAGE_SIZE = 200
DEFAULT_PAGE_SIZE = 50


def _apply_filters(
    stmt: Select[Any],
    *,
    search: str | None,
    category: str | None,
    account_id: int | None,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
) -> Select[Any]:
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Transaction.merchant.ilike(pattern),
                Transaction.description.ilike(pattern),
            )
        )
    if category:
        stmt = stmt.where(Transaction.category == category)
    if account_id is not None:
        stmt = stmt.where(Transaction.account_id == account_id)
    if date_from is not None:
        stmt = stmt.where(Transaction.transaction_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(Transaction.transaction_date <= date_to)
    if status and status != "all":
        stmt = stmt.where(Transaction.status == status)
    return stmt


def _to_read_model(row: Transaction) -> TransactionRead:
    return transaction_to_read(row)


@router.get("", response_model=PaginatedTransactions)
def list_transactions(
    search: str | None = None,
    category: str | None = None,
    accountId: str | None = None,
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    status: str | None = None,
    page: int = 1,
    pageSize: int = DEFAULT_PAGE_SIZE,
    db: Session = Depends(get_db),
) -> PaginatedTransactions:
    if page < 1:
        raise HTTPException(status_code=400, detail="page must be >= 1")
    if pageSize < 1 or pageSize > MAX_PAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"pageSize must be between 1 and {MAX_PAGE_SIZE}",
        )

    account_id: int | None = None
    if accountId:
        try:
            account_id = int(accountId)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="accountId must be an integer") from exc

    filters = {
        "search": search,
        "category": category,
        "account_id": account_id,
        "date_from": date_from,
        "date_to": date_to,
        "status": status,
    }

    count_stmt = _apply_filters(select(func.count(Transaction.id)), **filters)
    total = db.scalar(count_stmt) or 0

    stmt = _apply_filters(
        select(Transaction).options(selectinload(Transaction.account)),
        **filters,
    )
    stmt = (
        stmt.order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .offset((page - 1) * pageSize)
        .limit(pageSize)
    )
    rows = db.scalars(stmt).all()

    return PaginatedTransactions(
        items=[transaction_to_read(row) for row in rows],
        total=total,
        page=page,
        page_size=pageSize,
    )
