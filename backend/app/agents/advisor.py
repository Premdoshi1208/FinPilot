from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState


def advisor_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "advisor", "running", "Synthesizing grounded recommendations.")
    facts = {
        "monthly": (state.get("transaction_summary") or {}).get("monthly"),
        "health": state.get("health") or {},
        "subscriptions": [
            item for item in (state.get("subscriptions") or []) if item.get("kind") == "subscription"
        ],
        "recurringCommitments": [
            item for item in (state.get("subscriptions") or []) if item.get("kind") != "subscription"
        ],
        "anomalies": state.get("anomalies") or [],
        "spending_notes": state.get("spending_notes") or {},
        "subscription_notes": state.get("subscription_notes") or {},
        "cash_flow_notes": state.get("cash_flow_notes") or {},
        "risk_notes": state.get("risk_notes") or {},
        "balances": (state.get("transaction_summary") or {}).get("balances"),
        "rules": (
            "Never call rent, housing, utilities, insurance, or transit a subscription. "
            "Do not recommend cancelling essential housing. Prioritize discretionary "
            "subscriptions and one-time anomalies. Synthesize; do not repeat detector titles."
        ),
    }
    notes = interpret_role("advisor", facts)
    emit_event(run_id, "advisor", "completed", notes.summary)
    return {
        "advisor_notes": notes.model_dump(),
        "recommendations": notes.recommendations,
        "errors": [],
    }
