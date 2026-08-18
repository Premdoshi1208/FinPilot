from __future__ import annotations

import logging
import re
import time
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class AgentInterpretation(BaseModel):
    summary: str
    findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list)


class AdvisorInterpretation(AgentInterpretation):
    recommendations: list[str] = Field(default_factory=list)


class AiUnavailableError(RuntimeError):
    pass


def groq_configured() -> bool:
    return get_settings().groq_configured


def _chat_model():
    settings = get_settings()
    if not settings.groq_configured:
        raise AiUnavailableError("GROQ_API_KEY is not configured")
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        temperature=0,
        max_retries=0,
    )


SYSTEM_RULES = (
    "You are FinPilot, a grounded personal financial intelligence assistant. "
    "Use only the supplied structured facts. Never invent balances, transactions, "
    "percentages, forecasts, or recommendations. If a value is missing, say so. "
    "Never expose JSON keys, evidence IDs, source tags, or internal field names. "
    "Never call rent, housing, utilities, insurance, or transit a subscription. "
    "Those are recurring commitments. Subscriptions are digital or service memberships "
    "such as streaming or software. Do not recommend cancelling essential housing. "
    "Do not claim unused subscriptions, bank sync, fraud prevention, or investment advice. "
    "This is financial intelligence, not regulated financial advice. "
    "Prefer wording such as review or potentially unnecessary when usage is unknown."
)

ROLE_RULES = {
    "ask_finpilot": (
        "Answer only the user's question in 100–250 words. Be direct, scannable, and human. "
        "Use short markdown: bold labels, numbered lists, and short paragraphs. "
        "Do not dump every known metric. Do not write an 8-section report. "
        "Do not include citations or evidence IDs in the prose; citations are a separate field. "
        "Citation labels must be human phrases such as Monthly cash flow or Housing spending. "
        "Overspending means discretionary or anomalous spend, not the largest essential fixed bill. "
        "Housing may be mentioned as the largest fixed commitment only after actionable items. "
        "For a named month, compare it to the previous month. Cite increaseDrivers as the cause of "
        "the increase. Do not cite unchanged recurring expenses as the reason the month was more expensive. "
        "Use displayDate / transactionDate values as calendar dates; never convert DATE fields across timezones."
    ),
    "advisor": (
        "Synthesize 2–4 prioritized recommendations. Do not repeat detector titles. "
        "Distinguish essential recurring commitments from discretionary subscriptions. "
        "Never describe Harbor Residences or rent as a subscription."
    ),
    "subscription": (
        "Discuss kind=subscription items as subscriptions. "
        "Mention other recurring items only as commitments, never as subscriptions."
    ),
    "spending": "Explain category and merchant concentration without inventing totals.",
    "cash_flow": "Explain historical nets and any supplied forecast. Do not invent balances.",
    "risk": "Explain statistical anomalies with the supplied observed vs typical amounts.",
}


def _schema_instructions(schema: type[BaseModel]) -> str:
    return (
        "Return JSON that matches this schema exactly. Do not wrap the JSON in markdown. "
        f"{schema.model_json_schema()}"
    )


def _structured_attempts(model_name: str) -> list[tuple[str, dict[str, Any]]]:
    """openai/gpt-oss-* on Groq ignores tool_choice and rejects strict nested optionals."""
    if "gpt-oss" in model_name:
        return [("json_mode", {"method": "json_mode"})]
    return [
        ("json_schema", {"method": "json_schema", "strict": True}),
        ("json_mode", {"method": "json_mode"}),
        ("function_calling", {"method": "function_calling"}),
    ]


def _retry_after_seconds(exc: Exception) -> float | None:
    text = str(exc)
    match = re.search(r"try again in ([0-9.]+)s", text, re.I)
    if match:
        return min(float(match.group(1)) + 0.25, 20.0)
    if "rate_limit_exceeded" in text or "Error code: 429" in text:
        return 2.0
    return None


def interpret_with_llm(
    role: str,
    facts: dict[str, Any],
    schema: type[BaseModel] = AgentInterpretation,
) -> BaseModel:
    from langchain_core.messages import HumanMessage, SystemMessage

    payload = (
        f"Role: {role}\n"
        f"{ROLE_RULES.get(role, '')}\n"
        "Interpret the following deterministic financial facts. "
        "Do not recalculate totals; explain and prioritize them.\n"
        f"Facts: {facts}\n"
        f"{_schema_instructions(schema)}"
    )
    messages = [
        SystemMessage(content=SYSTEM_RULES),
        HumanMessage(content=payload),
    ]
    model = _chat_model()
    last_error: Exception | None = None
    for name, kwargs in _structured_attempts(get_settings().groq_model):
        try:
            result = model.with_structured_output(schema, **kwargs).invoke(messages)
            if not isinstance(result, BaseModel):
                result = schema.model_validate(result)
            return result
        except Exception as exc:
            last_error = exc
            logger.warning(
                "structured LLM output failed for role=%s method=%s: %s",
                role,
                name,
                exc,
            )
            wait_s = _retry_after_seconds(exc)
            if wait_s is None:
                continue
            logger.warning("Groq rate limited for role=%s; waiting %.1fs", role, wait_s)
            time.sleep(wait_s)
            try:
                result = model.with_structured_output(schema, **kwargs).invoke(messages)
                if not isinstance(result, BaseModel):
                    result = schema.model_validate(result)
                return result
            except Exception as retry_exc:
                last_error = retry_exc
                logger.warning(
                    "structured LLM retry failed for role=%s method=%s: %s",
                    role,
                    name,
                    retry_exc,
                )
    if last_error is not None:
        raise last_error
    raise RuntimeError("structured LLM output produced no result")


def fallback_interpretation(role: str, facts: dict[str, Any]) -> AgentInterpretation:
    findings: list[str] = []
    recommendations: list[str] = []
    summary = "Deterministic analysis completed without LLM interpretation."

    if role == "spending":
        categories = (facts.get("analytics") or {}).get("spendingByCategory") or []
        merchants = facts.get("topMerchants") or []
        if categories:
            top = categories[0]
            findings.append(
                f"Largest spending category is {top.get('category')} at {top.get('amount')}."
            )
        if merchants:
            findings.append(
                f"Highest merchant concentration this month is {merchants[0].get('merchant')}."
            )
        monthly = facts.get("monthly") or {}
        if monthly.get("expenses"):
            findings.append(f"This month's expenses are {monthly.get('expenses')}.")
        summary = "Spending was summarized from calculated category and merchant totals."
        recommendations.append("Review the largest category and merchant concentrations.")
    elif role == "subscription":
        subs = [item for item in (facts.get("subscriptions") or []) if item.get("kind", "subscription") == "subscription"]
        commitments = facts.get("recurringCommitments") or [
            item for item in (facts.get("subscriptions") or []) if item.get("kind") != "subscription"
        ]
        findings.append(f"{len(subs)} digital/service subscriptions were detected.")
        if subs:
            names = ", ".join(str(item.get("merchant")) for item in subs[:4])
            monthly = sum(float(item.get("averageAmount") or 0) for item in subs)
            findings.append(f"{names} total about ${monthly:,.2f}/month.")
            recommendations.append("Review whether these discretionary subscriptions are still needed.")
        if commitments:
            top = commitments[0]
            findings.append(
                f"{top.get('merchant')} is a {str(top.get('displayLabel') or 'recurring commitment').lower()}, not a subscription."
            )
        summary = "Subscriptions were separated from essential recurring commitments."
    elif role == "advisor":
        monthly = facts.get("monthly") or {}
        rate = monthly.get("savingsRatePercent")
        if rate is not None and rate < 10:
            recommendations.append("Savings rate is below 10% this month; review the largest discretionary categories.")
        subs = facts.get("subscriptions") or []
        if subs:
            recommendations.append("Review discretionary subscriptions before essential fixed costs.")
        commitments = facts.get("recurringCommitments") or []
        housing = next((item for item in commitments if item.get("commitmentType") == "housing"), None)
        if housing:
            findings.append(
                f"Housing is the largest fixed monthly commitment at {housing.get('merchant')} "
                f"({housing.get('averageAmount')}/month). Do not treat it as a cancellable subscription."
            )
        if (facts.get("anomalies") or []):
            recommendations.append("Review material anomalies and confirm the underlying activity is expected.")
        health = facts.get("health") or {}
        if health and health.get("value") is not None:
            findings.append(f"Explainable health score is {health.get('value')}.")
        if not recommendations:
            recommendations.append("Maintain the current surplus and keep discretionary recurring costs in view.")
        summary = "Advisory recommendations distinguish essential commitments from discretionary subscriptions."
    elif role == "cash_flow":
        monthly = facts.get("monthly") or {}
        findings.append(
            f"This month's net cash flow is {monthly.get('netCashFlow')}."
        )
        if facts.get("hasForecast"):
            findings.append("A 30/60/90-day cash-flow trajectory was projected from recent monthly averages.")
        elif facts.get("transactionCount"):
            findings.append("There is not enough history to publish a cash-flow forecast.")
        if facts.get("relativeCashFlow"):
            findings.append("Charted cash flow is cumulative activity because no account balance was supplied.")
        summary = "Cash-flow interpretation is grounded in historical monthly nets."
        recommendations.append("Add current account balances to turn relative cash flow into a funded trajectory.")
    elif role == "risk":
        anomalies = facts.get("anomalies") or []
        findings.append(f"{len(anomalies)} material anomalies were detected.")
        for item in anomalies[:3]:
            findings.append(str(item.get("title")))
        if anomalies:
            recommendations.append("Inspect the highest-impact anomalies and confirm they are expected.")
        summary = "Risk findings are statistical outliers from stored transactions."
    else:
        findings.append("Specialist analysis is ready for review.")

    return AgentInterpretation(
        summary=summary,
        findings=[item for item in findings if item],
        recommendations=recommendations,
        confidence=0.55 if groq_configured() else 0.5,
        evidence_ids=[],
    )


def interpret_role(role: str, facts: dict[str, Any]) -> AgentInterpretation:
    if groq_configured():
        try:
            result = interpret_with_llm(role, facts)
            if isinstance(result, AgentInterpretation):
                return result
            return AgentInterpretation.model_validate(result.model_dump())
        except AiUnavailableError:
            pass
        except Exception:
            logger.exception("LLM interpretation failed for role=%s", role)
    return fallback_interpretation(role, facts)
