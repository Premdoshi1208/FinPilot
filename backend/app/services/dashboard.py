from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import AGENT_DEFINITIONS
from app.models.agent import AgentEvent, AgentRun
from app.models.insight import FinancialInsight
from app.models.transaction import Transaction
from app.schemas.dashboard import DashboardSummary, HealthComponentRead, MetricValue
from app.services.balances import account_balance_snapshot
from app.services.cashflow_forecast import build_cash_flow_series
from app.services.financial_engine import calculate_monthly_summary
from app.services.health_score import calculate_health_score
from app.services.money import percent_to_ratio
from app.services.serializers import (
    agent_status_from_events,
    insight_to_read,
    transaction_to_read,
)


def build_agent_statuses(db: Session, has_data: bool) -> list:
    latest_run = db.scalar(select(AgentRun).order_by(AgentRun.id.desc()).limit(1))
    events = []
    if latest_run is not None:
        events = db.scalars(
            select(AgentEvent)
            .where(AgentEvent.run_id == latest_run.id)
            .order_by(AgentEvent.id.desc())
        ).all()
    latest_by_agent: dict[str, AgentEvent] = {}
    for event in events:
        latest_by_agent.setdefault(event.agent, event)

    return [
        agent_status_from_events(
            agent_id,
            latest_run,
            latest_by_agent.get(agent_id),
            has_data,
        )
        for agent_id, _name in AGENT_DEFINITIONS
    ]


def build_dashboard_summary(db: Session) -> DashboardSummary:
    today = date.today()
    summary = calculate_monthly_summary(db)
    snapshot = account_balance_snapshot(db)
    health = calculate_health_score(db)
    has_data = summary["transaction_count"] > 0

    recent_rows = db.scalars(
        select(Transaction)
        .options(selectinload(Transaction.account))
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(8)
    ).all()
    insight_rows = db.scalars(
        select(FinancialInsight).order_by(FinancialInsight.created_at.desc()).limit(8)
    ).all()

    return DashboardSummary(
        net_worth=MetricValue(
            value=snapshot["net_worth"],
            currency=snapshot["currency"],
            as_of=today.isoformat(),
        ),
        cash_available=MetricValue(
            value=snapshot["cash_available"],
            currency=snapshot["currency"],
            as_of=today.isoformat(),
        ),
        monthly_cash_flow=MetricValue(
            value=float(summary["net_cash_flow"]),
            currency="USD",
            as_of=today.isoformat(),
            context=(
                f"{float(summary['savings_rate']):.1f}% savings rate"
                if summary["savings_rate"] is not None
                else None
            ),
        ),
        financial_health=MetricValue(
            value=float(health["value"]) if health else None,
            as_of=today.isoformat(),
            context=(health.get("band") if health else None),
        ),
        cash_flow=build_cash_flow_series(db),
        recent_transactions=[transaction_to_read(row) for row in recent_rows],
        insights=[insight_to_read(row) for row in insight_rows],
        agents=build_agent_statuses(db, has_data),
        health_breakdown=[
            HealthComponentRead(
                id=str(item.get("id")),
                label=str(item.get("label") or item.get("id")),
                score=item.get("score"),
                rating=str(item.get("rating") or "Not available"),
                reason=str(item.get("reason") or ""),
                weight=item.get("weight"),
            )
            for item in ((health or {}).get("components") or [])
        ],
        savings_rate=percent_to_ratio(summary["savings_rate"]),
    )


def transaction_count(db: Session) -> int:
    return db.scalar(select(func.count(Transaction.id))) or 0
