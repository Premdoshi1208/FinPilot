from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.insight import FinancialInsight
from app.schemas.dashboard import FinancialInsightRead
from app.services.serializers import insight_to_read


router = APIRouter(prefix="/v1", tags=["insights"])


@router.get("/insights", response_model=list[FinancialInsightRead])
def list_insights(db: Session = Depends(get_db)) -> list[FinancialInsightRead]:
    rows = db.scalars(
        select(FinancialInsight).order_by(FinancialInsight.created_at.desc(), FinancialInsight.id.desc())
    ).all()
    return [insight_to_read(row) for row in rows]
