import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import distinct, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import ALLOWED_CSV_CONTENT_TYPES, MAX_CSV_BYTES
from app.db.database import get_db
from app.models.account import Account
from app.models.transaction import Transaction
from app.schemas.transaction import DataStatus, TransactionImportResult
from app.services.transaction_import import (
    CsvImportError,
    import_transactions_from_csv,
    parse_import_mode,
    parse_mapping,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/data", tags=["data"])


@router.get("/status", response_model=DataStatus)
def data_status(db: Session = Depends(get_db)) -> DataStatus:
    settings = get_settings()
    transaction_count = db.scalar(select(func.count(Transaction.id))) or 0
    account_count = db.scalar(select(func.count(Account.id))) or 0
    source_count = account_count or (
        db.scalar(select(func.count(distinct(Transaction.source)))) or 0
    )
    last_import = db.scalar(select(func.max(Transaction.created_at)))
    connected = transaction_count > 0
    return DataStatus(
        connected=connected,
        state="connected" if connected else "disconnected",
        source_count=source_count,
        last_import_at=last_import.isoformat() if last_import is not None else None,
        message=(
            "Financial data connected"
            if connected
            else "No financial data connected"
        ),
        ai_available=settings.groq_configured,
    )


@router.post("/import/csv", response_model=TransactionImportResult)
async def import_csv(
    file: UploadFile = File(...),
    mapping: str = Form(...),
    mode: str = Form("append"),
    preserve_balances: bool = Form(False),
    db: Session = Depends(get_db),
) -> TransactionImportResult:
    filename = (file.filename or "upload.csv").split("/")[-1].split("\\")[-1]
    lowered = filename.lower()
    if lowered and not lowered.endswith(".csv"):
        raise HTTPException(status_code=400, detail="file must be a CSV")

    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type and content_type not in ALLOWED_CSV_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="file must be a CSV")

    import_mode = "append"
    try:
        import_mode = parse_import_mode(mode)
        column_mapping = parse_mapping(mapping)
        content = await file.read()
        if len(content) > MAX_CSV_BYTES:
            raise HTTPException(status_code=400, detail="CSV exceeds the 5MB upload limit")
        if not content:
            raise CsvImportError("CSV file is empty")
        result = import_transactions_from_csv(
            db,
            content,
            column_mapping,
            mode=import_mode,
            preserve_balances=preserve_balances if import_mode == "replace" else False,
        )
        db.commit()
        logger.info(
            "csv import complete mode=%s imported=%s skipped=%s failed=%s removed_tx=%s",
            result.mode,
            result.imported,
            result.skipped_duplicates,
            result.failed,
            result.removed_transactions,
        )
        return result
    except HTTPException:
        db.rollback()
        raise
    except CsvImportError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SQLAlchemyError:
        db.rollback()
        logger.exception("csv import persistence failed")
        detail = (
            "Unable to persist imported transactions. Existing financial data was not changed."
            if import_mode == "replace"
            else "Unable to persist imported transactions"
        )
        raise HTTPException(status_code=500, detail=detail) from None
