from __future__ import annotations

import re

from app.schemas.chat import ChatAnswer, ChatCitation


GREETING_RE = re.compile(r"^(hi|hello|hey|yo|good (morning|afternoon|evening))[\s!.?,]*$", re.I)
THANKS_RE = re.compile(r"^(thanks|thank you|thx|appreciate it)[\s!.?,]*$", re.I)
HOW_ARE_YOU_RE = re.compile(r"^(how are you|how's it going|how are things)[\s!.?]*$", re.I)

INTERNAL_KEY_LABELS = {
    "monthlyRecurringTotal": "Recurring commitments",
    "monthlySubscriptionTotal": "Subscriptions",
    "monthlyCommitmentTotal": "Recurring commitments",
    "spendingByCategory": "Spending by category",
    "cashFlowHistory": "Cash-flow history",
    "topMerchants": "Top merchants",
    "recurringCommitments": "Recurring commitments",
    "recurringPayments": "Recurring payments",
    "subscriptionMonthly": "Subscription spend",
    "financialHealth": "Financial health",
    "netCashFlow": "Monthly cash flow",
    "savingsRatePercent": "Savings rate",
    "periodComparison": "Month comparison",
    "increaseDrivers": "Spending increases",
    "baselineUnchanged": "Unchanged recurring expenses",
    "overspending": "Overspending review",
    "actionablePurchases": "Discretionary purchases",
    "largestFixedCommitment": "Largest fixed commitment",
}

BUSY_MESSAGE = (
    "FinPilot's AI service is temporarily busy. Your financial data is safe. "
    "Please try again in a moment."
)


MONTH_RE = re.compile(
    r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)\b",
    re.I,
)


def _is_period_question(text: str) -> bool:
    has_month = bool(MONTH_RE.search(text))
    change_words = (
        "why",
        "expensive",
        "increase",
        "increased",
        "higher",
        "changed",
        "change",
        "last month",
        "versus",
        "compared",
        "cost so much",
    )
    if has_month and any(token in text for token in change_words + ("spend", "cost")):
        return True
    return "last month" in text and any(
        token in text for token in ("why", "expensive", "change", "changed", "spend")
    )


def classify_chat_intent(message: str) -> str:
    text = (message or "").strip()
    if not text:
        return "empty"
    if GREETING_RE.match(text):
        return "greeting"
    if HOW_ARE_YOU_RE.match(text):
        return "smalltalk"
    if THANKS_RE.match(text):
        return "thanks"
    lowered = text.casefold()
    if any(token in lowered for token in ("afford", "vacation")):
        return "affordability"
    if "health" in lowered:
        return "health"
    if "subscription" in lowered:
        return "subscriptions"
    if "cash flow" in lowered or "cashflow" in lowered:
        return "cash_flow"
    if "overspend" in lowered:
        return "overspending"
    if _is_period_question(lowered):
        return "period_change"
    if "spending" in lowered:
        return "spending"
    return "financial"


def canned_response(intent: str) -> ChatAnswer | None:
    if intent == "greeting":
        return ChatAnswer(
            content=(
                "Hi! I’m FinPilot. Ask me anything about your spending, cash flow, "
                "subscriptions, financial health, or recent transactions."
            ),
            citations=[],
            follow_ups=[
                "What is affecting my cash flow?",
                "Where am I overspending?",
                "What subscriptions should I review?",
            ],
        )
    if intent == "smalltalk":
        return ChatAnswer(
            content="Doing well and ready to help with your finances. What would you like to look at?",
            citations=[],
            follow_ups=[
                "Explain my financial health score",
                "What subscriptions should I review?",
            ],
        )
    if intent == "thanks":
        return ChatAnswer(
            content="You’re welcome.",
            citations=[],
            follow_ups=[],
        )
    return None


def facts_for_intent(facts: dict, intent: str) -> dict:
    monthly = facts.get("monthly") or {}
    if intent == "subscriptions":
        return {
            "subscriptions": facts.get("subscriptions") or [],
            "recurringCommitments": facts.get("recurringCommitments") or [],
            "monthlySubscriptionTotal": facts.get("monthlySubscriptionTotal"),
            "monthly": monthly,
        }
    if intent == "cash_flow":
        return {
            "monthly": monthly,
            "cashFlowHistory": facts.get("cashFlowHistory") or [],
            "anomalies": facts.get("anomalies") or [],
            "recurringCommitments": facts.get("recurringCommitments") or [],
            "relativeCashFlow": facts.get("relativeCashFlow"),
            "periodComparison": facts.get("periodComparison"),
        }
    if intent == "health":
        return {
            "health": facts.get("health"),
            "monthly": monthly,
            "balances": facts.get("balances"),
        }
    if intent == "affordability":
        return {
            "monthly": monthly,
            "balances": facts.get("balances"),
        }
    if intent == "overspending":
        return {
            "overspending": facts.get("overspending"),
            "anomalies": facts.get("anomalies") or [],
            "subscriptions": facts.get("subscriptions") or [],
            "recurringCommitments": facts.get("recurringCommitments") or [],
            "monthly": monthly,
        }
    if intent == "period_change":
        return {
            "periodComparison": facts.get("periodComparison"),
            "anomalies": facts.get("anomalies") or [],
            "recurringCommitments": facts.get("recurringCommitments") or [],
            "subscriptions": facts.get("subscriptions") or [],
        }
    if intent == "spending":
        return {
            "monthly": monthly,
            "analytics": {
                "spendingByCategory": (facts.get("analytics") or {}).get("spendingByCategory"),
            },
            "topMerchants": facts.get("topMerchants"),
            "subscriptions": facts.get("subscriptions"),
            "recurringCommitments": facts.get("recurringCommitments"),
            "anomalies": facts.get("anomalies"),
            "periodComparison": facts.get("periodComparison"),
        }
    return {
        "monthly": monthly,
        "balances": facts.get("balances"),
        "health": facts.get("health"),
        "analytics": {
            "spendingByCategory": (facts.get("analytics") or {}).get("spendingByCategory"),
            "ratios": (facts.get("analytics") or {}).get("ratios"),
        },
        "topMerchants": facts.get("topMerchants"),
        "subscriptions": facts.get("subscriptions"),
        "recurringCommitments": facts.get("recurringCommitments"),
        "anomalies": facts.get("anomalies"),
        "relativeCashFlow": facts.get("relativeCashFlow"),
    }


def follow_ups_for_intent(intent: str) -> list[str]:
    mapping = {
        "cash_flow": ["What changed from last month?", "Why was July expensive?", "How can I save $500/month?"],
        "overspending": [
            "Why was July expensive?",
            "What subscriptions should I review?",
            "What is affecting my cash flow?",
        ],
        "period_change": [
            "Where am I overspending?",
            "What subscriptions should I review?",
            "What is affecting my cash flow?",
        ],
        "spending": ["What subscriptions should I review?", "Why was July expensive?", "What is affecting my cash flow?"],
        "subscriptions": ["How can I save $500/month?", "What is affecting my cash flow?"],
        "health": ["What is affecting my cash flow?", "What subscriptions should I review?"],
        "affordability": ["Add my account balances", "What is affecting my cash flow?"],
        "financial": ["What subscriptions should I review?", "Explain my financial health score"],
    }
    return mapping.get(intent, mapping["financial"])


def sanitize_chat_content(text: str) -> str:
    cleaned = text or ""
    cleaned = re.sub(r"\(source:\s*facts?\s*\d+\)", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\(source:[^)]+\)", "", cleaned, flags=re.I)

    def replace_key(match: re.Match[str]) -> str:
        key = match.group(1)
        return INTERNAL_KEY_LABELS.get(key, key)

    cleaned = re.sub(r"\[[\"']([A-Za-z][A-Za-z0-9_]*)[\"']\]", replace_key, cleaned)
    cleaned = re.sub(r"`([A-Za-z][A-Za-z0-9_]*)`", replace_key, cleaned)
    for key, label in INTERNAL_KEY_LABELS.items():
        cleaned = re.sub(rf"\b{key}\b", label, cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned


def humanize_citations(citations: list[ChatCitation] | None) -> list[ChatCitation]:
    seen: set[str] = set()
    result: list[ChatCitation] = []
    for item in citations or []:
        raw = (item.label or item.source or "").strip()
        label = INTERNAL_KEY_LABELS.get(raw, raw)
        label = re.sub(r"[_./]+", " ", label).strip()
        label = label[:1].upper() + label[1:] if label else "Financial engine"
        if label.casefold() in seen:
            continue
        seen.add(label.casefold())
        result.append(ChatCitation(label=label, source=item.source or ""))
    return result
