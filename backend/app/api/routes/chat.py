from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.llm import AiUnavailableError, groq_configured, interpret_with_llm
from app.db.database import get_db
from app.schemas.chat import (
    ChatAnswer,
    ChatBreakdown,
    ChatBreakdownRow,
    ChatCitation,
    ChatMessage,
    ChatRequest,
    ChatResponse,
)
from app.services.affordability import compute_affordability, extract_purchase_amount, looks_like_affordability
from app.services.chat_intent import (
    BUSY_MESSAGE,
    canned_response,
    classify_chat_intent,
    facts_for_intent,
    follow_ups_for_intent,
    humanize_citations,
    sanitize_chat_content,
)
from app.services.facts import build_structured_facts
from app.services.money import format_usd, json_safe
from app.services.period_analysis import comparison_for_question, overspending_analysis


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["chat"])

DISCLAIMER = (
    "FinPilot provides financial intelligence based on imported activity. "
    "It is not regulated financial advice."
)


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    message = (payload.message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    intent = classify_chat_intent(message)
    canned = canned_response(intent)
    if canned is not None:
        return _response(payload.conversation_id, canned, disclaimer=False)

    facts = build_structured_facts(db)
    if intent in {"period_change", "overspending", "spending", "cash_flow"}:
        comparison = comparison_for_question(db, message)
        if comparison:
            facts["periodComparison"] = comparison
    if intent == "overspending":
        facts["overspending"] = overspending_analysis(db, facts)

    affordability = None
    if intent == "affordability" or looks_like_affordability(message):
        amount = extract_purchase_amount(message)
        if amount is not None:
            affordability = compute_affordability(db, amount)
            if affordability.get("status") == "insufficient_data":
                answer = ChatAnswer(
                    content=(
                        f"I can estimate your monthly cash flow, but I don't yet know your current "
                        f"available balance, so I can't responsibly determine whether the "
                        f"{format_usd(amount)} purchase is affordable. Add your account balance in "
                        "Data Sources and I can calculate it."
                    ),
                    citations=[ChatCitation(label="Account balances", source="balances")],
                    follow_ups=["What is affecting my cash flow?", "Where am I overspending?"],
                )
                return _response(
                    payload.conversation_id,
                    answer,
                    breakdown=_affordability_breakdown(affordability),
                )

    if not groq_configured():
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ai_unavailable",
                "message": "AI configuration required. Add GROQ_API_KEY to the backend environment and restart the API.",
            },
        )

    prompt_facts = {
        "question": message,
        "facts": facts_for_intent(facts, intent),
        "affordability": affordability,
        "instructions": _instructions_for_intent(intent),
    }

    try:
        answer = interpret_with_llm("ask_finpilot", json_safe(prompt_facts), schema=ChatAnswer)
        if not isinstance(answer, ChatAnswer):
            answer = ChatAnswer.model_validate(answer)
    except AiUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ai_unavailable",
                "message": "AI configuration required. Add GROQ_API_KEY to the backend environment and restart the API.",
            },
        ) from exc
    except Exception as exc:
        logger.exception("chat completion failed")
        message_text = BUSY_MESSAGE if "429" in str(exc) or "rate_limit" in str(exc).lower() else (
            "FinPilot's AI service could not complete this request. Your financial data is unchanged."
        )
        raise HTTPException(
            status_code=503,
            detail={"code": "ai_unavailable", "message": message_text},
        ) from None

    answer.content = sanitize_chat_content(answer.content)
    answer.citations = humanize_citations(answer.citations)
    if not answer.follow_ups:
        answer.follow_ups = follow_ups_for_intent(intent)
    return _response(
        payload.conversation_id,
        answer,
        breakdown=_affordability_breakdown(affordability) if affordability else None,
    )


def _instructions_for_intent(intent: str) -> str:
    base = (
        "Answer only the user's question from the supplied facts. "
        "If a required number is missing, say there is insufficient data. "
        "Do not invent balances or transaction amounts. "
        "Do not expose internal field names. "
        "Use displayDate and transactionDate as calendar dates; do not convert timezones."
    )
    if intent == "overspending":
        return (
            f"{base} Overspending means discretionary or anomalous spend you can change: "
            "unusual purchases, rising discretionary categories, and subscriptions. "
            "Do not equate the largest essential fixed expense with overspending. "
            "Housing, utilities, transit, and insurance may be mentioned only as the largest "
            "fixed commitment, after the actionable items."
        )
    if intent == "period_change":
        return (
            f"{base} Compare the named month against the previous month using periodComparison. "
            "Separate baseline expenses that explain total spending level from actual changes "
            "that explain the month-over-month increase. "
            "The primary cause of the increase is the largest item in increaseDrivers. "
            "Do not cite baselineUnchanged recurring expenses as the reason the month was more expensive."
        )
    if intent == "cash_flow":
        return (
            f"{base} Explain what moved net cash flow using the supplied history and anomalies. "
            "If periodComparison is present, treat increaseDrivers as the cause of any recent expense jump."
        )
    if intent == "subscriptions":
        return (
            f"{base} Discuss only kind=subscription items as subscriptions. "
            "Rent, housing, utilities, and transit are recurring commitments, not subscriptions."
        )
    return base


def _response(
    conversation_id: str | None,
    answer: ChatAnswer,
    *,
    breakdown: ChatBreakdown | None = None,
    disclaimer: bool = True,
) -> ChatResponse:
    content = answer.content.strip()
    if disclaimer and DISCLAIMER.lower() not in content.lower():
        content = f"{content}\n\n{DISCLAIMER}"
    return ChatResponse(
        conversation_id=conversation_id or str(uuid.uuid4()),
        message=ChatMessage(
            id=str(uuid.uuid4()),
            role="assistant",
            content=content,
            created_at=datetime.now(timezone.utc).isoformat(),
            citations=answer.citations or None,
            breakdown=breakdown,
            follow_ups=answer.follow_ups or None,
        ),
    )


def _affordability_breakdown(affordability: dict) -> ChatBreakdown:
    if affordability.get("status") == "calculated":
        return ChatBreakdown(
            title="Affordability calculation",
            rows=[
                ChatBreakdownRow(label="Current cash", value=_fmt(affordability.get("currentBalance"))),
                ChatBreakdownRow(label="Expected income", value=_fmt(affordability.get("expectedIncome"))),
                ChatBreakdownRow(label="Expected expenses", value=_fmt(affordability.get("expectedExpenses"))),
                ChatBreakdownRow(label="Proposed purchase", value=_fmt(affordability.get("proposedPurchase"))),
                ChatBreakdownRow(label="Projected balance", value=_fmt(affordability.get("projectedBalance"))),
            ],
        )
    return ChatBreakdown(
        title="Affordability calculation",
        rows=[
            ChatBreakdownRow(label="Status", value="Insufficient data"),
            ChatBreakdownRow(label="Reason", value=str(affordability.get("reason"))),
        ],
    )


def _fmt(value: float | None) -> str:
    if value is None:
        return "Unavailable"
    return format_usd(value)
