from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.agents.graph import GRAPH_NODE_NAMES, build_graph
from app.core.config import get_settings
from app.models.transaction import Transaction


def test_health_endpoint(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_contract(client) -> None:
    response = client.get("/v1/dashboard")
    assert response.status_code == 200
    payload = response.json()
    for key in (
        "netWorth",
        "cashAvailable",
        "monthlyCashFlow",
        "financialHealth",
        "cashFlow",
        "recentTransactions",
        "insights",
        "agents",
    ):
        assert key in payload
    assert "value" in payload["netWorth"]
    assert payload["cashAvailable"]["value"] is None or isinstance(payload["cashAvailable"]["value"], (int, float))


def test_transactions_and_analytics_endpoints(client, db) -> None:
    token = uuid4().hex[:8]
    merchant = f"TEST {token} Market"
    db.add(
        Transaction(
            transaction_date=date(2099, 5, 4),
            merchant=merchant,
            amount=Decimal("-32.10"),
            category="Groceries",
            status="posted",
            source="test",
            fingerprint=f"api-{token}-1",
        )
    )
    db.flush()
    tx_response = client.get("/v1/transactions", params={"search": merchant})
    assert tx_response.status_code == 200
    body = tx_response.json()
    assert body["total"] >= 1
    assert any(item["merchant"] == merchant for item in body["items"])

    analytics = client.get("/v1/analytics")
    assert analytics.status_code == 200
    payload = analytics.json()
    assert "ratios" in payload
    assert "spendingByCategory" in payload


def test_csv_import_endpoint_rejects_non_csv(client) -> None:
    response = client.post(
        "/v1/data/import/csv",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        data={"mapping": '{"date":"Date","merchant":"Merchant","amount":"Amount"}'},
    )
    assert response.status_code == 400


def test_csv_import_endpoint(client) -> None:
    token = uuid4().hex[:8]
    csv = (
        "Date,Merchant,Amount,Account,Category\n"
        f"2099-06-01,TEST {token} Coffee,-4.50,Test Checking,Food\n"
        f"2099-06-02,TEST {token} Payroll,2500.00,Test Checking,Income\n"
    ).encode("utf-8")
    mapping = '{"date":"Date","merchant":"Merchant","amount":"Amount","account":"Account","category":"Category"}'
    response = client.post(
        "/v1/data/import/csv",
        files={"file": ("sample.csv", csv, "text/csv")},
        data={"mapping": mapping},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["imported"] == 2
    assert payload["failed"] == 0
    assert payload["mode"] == "append"
    assert payload["removedTransactions"] == 0


def test_csv_import_rejects_invalid_mode(client) -> None:
    response = client.post(
        "/v1/data/import/csv",
        files={"file": ("sample.csv", b"Date,Merchant,Amount\n2099-01-01,A,-1.00\n", "text/csv")},
        data={
            "mapping": '{"date":"Date","merchant":"Merchant","amount":"Amount"}',
            "mode": "drop",
        },
    )
    assert response.status_code == 400


def test_csv_replace_endpoint_imports_and_clears(client, db) -> None:
    token = uuid4().hex[:8]
    db.add(
        Transaction(
            transaction_date=date(2099, 7, 1),
            merchant=f"OLD {token} Cafe",
            amount=Decimal("-9.00"),
            status="posted",
            source="test",
            fingerprint=f"api-old-{token}",
        )
    )
    db.flush()
    csv = (
        "Date,Merchant,Amount,Account,Category\n"
        f"2099-07-02,NEW {token} Payroll,100.00,Primary Checking,Income\n"
    ).encode("utf-8")
    response = client.post(
        "/v1/data/import/csv",
        files={"file": ("replace.csv", csv, "text/csv")},
        data={
            "mapping": '{"date":"Date","merchant":"Merchant","amount":"Amount","account":"Account","category":"Category"}',
            "mode": "replace",
            "preserve_balances": "false",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "replace"
    assert payload["imported"] == 1
    assert payload["removedTransactions"] >= 1
    leftover = client.get("/v1/transactions", params={"search": f"OLD {token} Cafe"})
    assert leftover.json()["total"] == 0
    imported = client.get("/v1/transactions", params={"search": f"NEW {token} Payroll"})
    assert imported.json()["total"] >= 1


def test_chat_unavailable_without_groq(client) -> None:
    if get_settings().groq_configured:
        pytest.skip("GROQ_API_KEY is configured")
    response = client.post("/v1/chat", json={"message": "Where am I overspending?"})
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["code"] == "ai_unavailable"


def test_agent_graph_structure() -> None:
    compiled = build_graph()
    assert set(GRAPH_NODE_NAMES) <= set(compiled.nodes)


def test_insights_and_agents_list(client) -> None:
    insights = client.get("/v1/insights")
    assert insights.status_code == 200
    assert isinstance(insights.json(), list)
    agents = client.get("/v1/agents")
    assert agents.status_code == 200
    ids = {item["id"] for item in agents.json()}
    assert {"spending", "subscription", "cash_flow", "risk", "advisor", "supervisor"} <= ids
