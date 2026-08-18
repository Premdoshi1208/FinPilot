from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.analytics import AnalyticsSummary
from app.services.analytics_engine import build_analytics_summary


router = APIRouter(prefix="/v1", tags=["analytics"])


@router.get("/analytics", response_model=AnalyticsSummary)
def get_analytics(db: Session = Depends(get_db)) -> dict:
    return build_analytics_summary(db)
