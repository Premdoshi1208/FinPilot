from app.models.account import Account
from app.models.agent import AgentEvent, AgentRun
from app.models.insight import FinancialInsight
from app.models.transaction import Transaction
from app.schemas.account import AccountRead
from app.schemas.agent import AgentEventRead, AgentRunRead
from app.schemas.dashboard import (
    AgentRead,
    FinancialInsightRead,
    InsightEvidence,
)
from app.schemas.transaction import TransactionRead
from app.core.constants import AGENT_IDS, AGENT_NAMES
from app.services.money import as_money, as_ratio, iso_date


def transaction_to_read(row: Transaction) -> TransactionRead:
    account = row.account
    return TransactionRead(
        id=str(row.id),
        date=row.transaction_date,
        merchant=row.merchant,
        description=row.description,
        account_id=str(row.account_id) if row.account_id is not None else "",
        account_name=account.name if account is not None else None,
        category=row.category,
        amount=row.amount,
        currency=account.currency if account is not None else "USD",
        status=row.status,
    )


def account_to_read(row: Account) -> AccountRead:
    return AccountRead(
        id=str(row.id),
        name=row.name,
        type=row.account_type or "depository",
        institution=row.institution,
        currency=row.currency,
        current_balance=row.current_balance,
        available_balance=row.available_balance,
        balance_as_of=row.balance_as_of,
    )


def insight_to_read(row: FinancialInsight) -> FinancialInsightRead:
    evidence_raw = row.evidence_json or []
    evidence: list[InsightEvidence] = []
    if isinstance(evidence_raw, list):
        for item in evidence_raw:
            if not isinstance(item, dict):
                continue
            evidence.append(
                InsightEvidence(
                    label=str(item.get("label") or "Evidence"),
                    detail=item.get("detail"),
                    transaction_ids=[
                        str(value) for value in (item.get("transactionIds") or item.get("transaction_ids") or [])
                    ]
                    or None,
                )
            )
    return FinancialInsightRead(
        id=str(row.id),
        severity=row.severity,
        category=row.category,
        title=row.title,
        description=row.description,
        financial_impact=as_money(row.financial_impact),
        currency=row.currency,
        confidence=as_ratio(row.confidence),
        source_agent=row.source_agent,
        evidence=evidence,
        timestamp=iso_date(row.created_at) or "",
        recommended_action=row.recommended_action,
    )


def agent_run_to_read(row: AgentRun) -> AgentRunRead:
    return AgentRunRead(
        id=str(row.id),
        status=row.status,
        started_at=iso_date(row.started_at),
        completed_at=iso_date(row.completed_at),
        agents=list(AGENT_IDS),
    )


def agent_event_to_read(row: AgentEvent) -> AgentEventRead:
    return AgentEventRead(
        run_id=str(row.run_id),
        agent=row.agent,
        status=row.status,
        message=row.message,
        timestamp=iso_date(row.created_at) or "",
    )


def agent_status_from_events(
    agent_id: str,
    latest_run: AgentRun | None,
    latest_event: AgentEvent | None,
    has_data: bool,
) -> AgentRead:
    status = "waiting"
    last_run_at = None
    last_duration_ms = None
    if latest_run is not None:
        last_run_at = iso_date(latest_run.started_at or latest_run.created_at)
        last_duration_ms = latest_run.duration_ms
        if latest_event is not None:
            status = latest_event.status
        elif latest_run.status in {"queued", "running", "completed", "failed"}:
            status = latest_run.status
        elif has_data:
            status = "idle"
    elif has_data:
        status = "idle"

    return AgentRead(
        id=agent_id,
        name=AGENT_NAMES.get(agent_id, agent_id),
        status=status,
        last_run_at=last_run_at,
        last_duration_ms=last_duration_ms,
    )
