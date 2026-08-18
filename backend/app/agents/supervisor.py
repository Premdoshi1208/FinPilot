from app.agents.events import emit_event
from app.agents.llm import interpret_role
from app.agents.state import FinPilotState
from app.db.database import SessionLocal
from app.services.facts import build_structured_facts


def supervisor_node(state: FinPilotState) -> dict:
    run_id = state["run_id"]
    emit_event(run_id, "supervisor", "running", "Gathering deterministic financial facts.")
    db = SessionLocal()
    try:
        facts = build_structured_facts(db)
    finally:
        db.close()

    emit_event(
        run_id,
        "supervisor",
        "completed",
        "Facts assembled. Dispatching spending, subscription, and cash-flow agents.",
    )
    return {
        "ai_available": bool(facts.get("aiAvailable")),
        "transaction_summary": {
            "transactionCount": facts.get("transactionCount"),
            "monthly": facts.get("monthly"),
            "topMerchants": facts.get("topMerchants"),
            "balances": facts.get("balances"),
        },
        "analytics": facts.get("analytics") or {},
        "subscriptions": facts.get("recurringPayments") or facts.get("subscriptions") or [],
        "cash_flow": {
            "history": facts.get("cashFlowHistory") or [],
            "forecast": facts.get("forecast") or [],
            "hasForecast": facts.get("hasForecast"),
            "relative": facts.get("relativeCashFlow"),
            "monthly": facts.get("monthly"),
        },
        "anomalies": facts.get("anomalies") or [],
        "health": facts.get("health") or {},
        "errors": [],
    }
