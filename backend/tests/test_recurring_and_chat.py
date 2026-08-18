from datetime import date, timedelta
from decimal import Decimal

from app.services.chat_intent import canned_response, classify_chat_intent, sanitize_chat_content
from app.services.subscription_detector import SimpleTransaction, classify_recurring, detect_subscriptions


def test_classifies_housing_not_subscription() -> None:
    kind, commitment_type, label, essential = classify_recurring("Harbor Residences", "Housing")
    assert kind == "recurring_commitment"
    assert commitment_type == "housing"
    assert essential
    assert "housing" in label.lower()


def test_classifies_utility_and_transit() -> None:
    utility = classify_recurring("Utility Grid", "Bills")
    transit = classify_recurring("Metro Transit", "Transport")
    assert utility[0] == "recurring_commitment"
    assert utility[1] == "utility"
    assert transit[0] == "recurring_commitment"
    assert transit[1] == "transit"


def test_classifies_streaming_as_subscription() -> None:
    streamly = classify_recurring("Streamly", "Subscriptions")
    tunebox = classify_recurring("TuneBox", None)
    assert streamly[0] == "subscription"
    assert tunebox[0] == "subscription"


def test_detected_streamly_has_subscription_kind() -> None:
    start = date(2026, 1, 3)
    rows = [
        SimpleTransaction(
            id=index,
            date=start + timedelta(days=30 * index),
            merchant="Streamly",
            amount=Decimal("-15.99"),
            category="Subscriptions",
        )
        for index in range(5)
    ]
    findings = detect_subscriptions(rows)
    assert findings
    assert findings[0]["kind"] == "subscription"


def test_chat_intents() -> None:
    assert classify_chat_intent("Hi") == "greeting"
    assert classify_chat_intent("How are you?") == "smalltalk"
    assert classify_chat_intent("thanks") == "thanks"
    assert classify_chat_intent("What subscriptions should I review?") == "subscriptions"
    assert classify_chat_intent("Where am I overspending?") == "overspending"
    assert classify_chat_intent("Why was July expensive?") == "period_change"
    assert classify_chat_intent("What is affecting my cash flow?") == "cash_flow"
    canned = canned_response("greeting")
    assert canned is not None
    assert "FinPilot" in canned.content


def test_sanitize_hides_internal_keys() -> None:
    text = 'See ["spendingByCategory"] and (source: facts 2)'
    cleaned = sanitize_chat_content(text)
    assert "spendingByCategory" not in cleaned
    assert "source: facts" not in cleaned.lower()
    assert "Spending by category" in cleaned
