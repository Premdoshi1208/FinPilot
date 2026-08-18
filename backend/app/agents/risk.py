from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState


def risk_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "risk", "running", "Prioritizing statistical anomalies and cash-flow risk.")
    facts = {
        "anomalies": state.get("anomalies") or [],
        "subscriptions": state.get("subscriptions") or [],
        "cash_flow": state.get("cash_flow") or {},
        "health": state.get("health") or {},
        "spending_notes": state.get("spending_notes") or {},
        "subscription_notes": state.get("subscription_notes") or {},
        "cash_flow_notes": state.get("cash_flow_notes") or {},
    }
    notes = interpret_role("risk", facts)
    emit_event(run_id, "risk", "completed", notes.summary)
    return {"risk_notes": notes.model_dump(), "errors": []}
