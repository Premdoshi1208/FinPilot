from typing import Annotated, Any, TypedDict
import operator


class FinPilotState(TypedDict, total=False):
    run_id: int
    ai_available: bool
    transaction_summary: dict[str, Any]
    analytics: dict[str, Any]
    subscriptions: list[dict[str, Any]]
    cash_flow: dict[str, Any]
    anomalies: list[dict[str, Any]]
    health: dict[str, Any]
    spending_notes: dict[str, Any]
    subscription_notes: dict[str, Any]
    cash_flow_notes: dict[str, Any]
    risk_notes: dict[str, Any]
    advisor_notes: dict[str, Any]
    recommendations: list[Any]
    errors: Annotated[list[str], operator.add]
