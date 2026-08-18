from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState


def spending_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "spending", "running", "Interpreting category and merchant spending.")
    facts = {
        "analytics": state.get("analytics"),
        "topMerchants": (state.get("transaction_summary") or {}).get("topMerchants"),
        "monthly": (state.get("transaction_summary") or {}).get("monthly"),
        "transactionCount": (state.get("transaction_summary") or {}).get("transactionCount"),
    }
    notes = interpret_role("spending", facts)
    emit_event(run_id, "spending", "completed", notes.summary)
    return {"spending_notes": notes.model_dump(), "errors": []}
