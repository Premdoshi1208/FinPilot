from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState


def subscription_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "subscription", "running", "Reviewing subscriptions and recurring commitments.")
    items = state.get("subscriptions") or []
    facts = {
        "subscriptions": [item for item in items if item.get("kind") == "subscription"],
        "recurringCommitments": [item for item in items if item.get("kind") != "subscription"],
        "monthly": (state.get("transaction_summary") or {}).get("monthly"),
        "rules": (
            "Only items with kind=subscription are digital/service subscriptions. "
            "Housing, utilities, transit, insurance, and loans are recurring commitments, "
            "not subscriptions. Do not recommend cancelling essential housing."
        ),
    }
    notes = interpret_role("subscription", facts)
    emit_event(run_id, "subscription", "completed", notes.summary)
    return {"subscription_notes": notes.model_dump(), "errors": []}
