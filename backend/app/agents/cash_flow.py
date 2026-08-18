from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState


def cash_flow_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "cash_flow", "running", "Interpreting historical cash flow and forecast.")
    facts = {
        "monthly": (state.get("cash_flow") or {}).get("monthly"),
        "cashFlowHistory": (state.get("cash_flow") or {}).get("history"),
        "forecast": (state.get("cash_flow") or {}).get("forecast"),
        "hasForecast": (state.get("cash_flow") or {}).get("hasForecast"),
        "relativeCashFlow": (state.get("cash_flow") or {}).get("relative"),
        "transactionCount": (state.get("transaction_summary") or {}).get("transactionCount"),
        "balances": (state.get("transaction_summary") or {}).get("balances"),
    }
    notes = interpret_role("cash_flow", facts)
    emit_event(run_id, "cash_flow", "completed", notes.summary)
    return {"cash_flow_notes": notes.model_dump(), "errors": []}
