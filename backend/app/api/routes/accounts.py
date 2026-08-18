import logging
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.account import Account
from app.schemas.account import AccountBalanceUpdate, AccountRead
from app.services.serializers import account_to_read


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountRead])
def list_accounts(db: Session = Depends(get_db)) -> list[AccountRead]:
    rows = db.scalars(select(Account).order_by(Account.name, Account.id)).all()
    return [account_to_read(row) for row in rows]


@router.patch("/{account_id}", response_model=AccountRead)
def update_account_balance(
    account_id: int,
    payload: AccountBalanceUpdate,
    db: Session = Depends(get_db),
) -> AccountRead:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    account.current_balance = payload.current_balance
    account.available_balance = payload.available_balance
    account.balance_as_of = payload.balance_as_of or date.today()
    db.commit()
    db.refresh(account)
    logger.info("account balance updated account_id=%s", account_id)
    return account_to_read(account)
