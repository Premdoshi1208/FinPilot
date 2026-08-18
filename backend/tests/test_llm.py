from app.agents.llm import _structured_attempts, fallback_interpretation


def test_gpt_oss_uses_json_mode_not_tools() -> None:
    attempts = _structured_attempts("openai/gpt-oss-120b")
    assert attempts == [("json_mode", {"method": "json_mode"})]


def test_other_models_keep_schema_and_tools() -> None:
    methods = [name for name, _ in _structured_attempts("llama-3.3-70b-versatile")]
    assert methods == ["json_schema", "json_mode", "function_calling"]


def test_retry_after_parses_groq_message() -> None:
    from app.agents.llm import _retry_after_seconds

    wait = _retry_after_seconds(
        RuntimeError("Please try again in 9.7725s. Need more tokens?")
    )
    assert wait is not None
    assert 9.7 < wait < 11


def test_fallback_interpretation_is_grounded() -> None:
    result = fallback_interpretation(
        "spending",
        {
            "analytics": {"spendingByCategory": [{"category": "Housing", "amount": 2100}]},
            "monthly": {"expenses": 2431},
        },
    )
    assert "Housing" in result.findings[0]
    assert result.summary
