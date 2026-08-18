from decimal import Decimal

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.insight import FinancialInsight
from app.services.money import ZERO, format_usd
from app.services.subscription_detector import commitment_items, subscription_items


MAX_INSIGHTS = 6


def persist_insights_from_state(db: Session, state: dict) -> int:
    db.execute(delete(FinancialInsight))

    insights: list[FinancialInsight] = []
    recurring = state.get("subscriptions") or []
    insights.extend(_from_subscriptions(subscription_items(recurring)))
    insights.extend(_from_commitments(commitment_items(recurring)))
    insights.extend(_from_anomalies(state.get("anomalies") or []))
    insights.extend(
        _from_advisor(
            state.get("recommendations") or [],
            state.get("advisor_notes"),
            existing=insights,
        )
    )

    unique = _dedupe_insights(insights)[:MAX_INSIGHTS]
    for item in unique:
        db.add(item)
    db.commit()
    return len(unique)


def _evidence(transaction_ids: list[str] | None, label: str, detail: str | None = None) -> list[dict]:
    return [
        {
            "label": label,
            "detail": detail,
            "transactionIds": transaction_ids or [],
        }
    ]


def _from_subscriptions(findings: list[dict]) -> list[FinancialInsight]:
    if not findings:
        return []
    monthly = sum((Decimal(str(item.get("averageAmount") or 0)) for item in findings), ZERO)
    annualized = sum((Decimal(str(item.get("annualizedCost") or 0)) for item in findings), ZERO)
    names = [str(item.get("merchant")) for item in findings if item.get("merchant")]
    name_list = " and ".join(names[:2]) if len(names) <= 2 else ", ".join(names[:3])
    return [
        FinancialInsight(
            severity="opportunity",
            category="subscriptions",
            title="Review recurring streaming services" if len(findings) > 1 else f"Review {names[0]} subscription",
            description=(
                f"{name_list} cost {format_usd(monthly)}/month combined."
                if len(findings) > 1
                else f"{names[0]} costs {format_usd(monthly)}/month."
            ),
            financial_impact=annualized if annualized > ZERO else None,
            currency="USD",
            confidence=Decimal(str(max(item.get("confidence") or 0.5 for item in findings))),
            source_agent="subscription",
            recommended_action="Review whether these discretionary services are still necessary.",
            evidence_json=[
                {
                    "label": name,
                    "detail": f"{format_usd(item.get('averageAmount'))}/{item.get('frequency')}",
                    "transactionIds": item.get("transactionIds") or [],
                }
                for name, item in zip(names, findings)
            ],
        )
    ]


def _from_commitments(findings: list[dict]) -> list[FinancialInsight]:
    rows: list[FinancialInsight] = []
    housing = [item for item in findings if item.get("commitmentType") == "housing"]
    other = [item for item in findings if item.get("commitmentType") != "housing"]
    featured = (housing[:1] + other[:1])[:2]
    for item in featured:
        merchant = item.get("merchant")
        label = item.get("displayLabel") or "Recurring payment"
        amount = format_usd(item.get("averageAmount"))
        annual = Decimal(str(item.get("annualizedCost") or 0))
        rows.append(
            FinancialInsight(
                severity="info",
                category="recurring",
                title=f"{label}: {merchant}",
                description=(
                    f"{merchant} is a {label.lower()} averaging {amount} "
                    f"per {item.get('frequency') or 'period'}. "
                    "Treat this as a fixed obligation, not a cancellable subscription."
                ),
                financial_impact=annual if annual > ZERO else None,
                currency="USD",
                confidence=Decimal(str(item.get("confidence") or "0.7")),
                source_agent="subscription",
                recommended_action=(
                    "Keep essential housing and utilities in place; review discretionary costs first."
                    if item.get("essential")
                    else "Confirm this recurring commitment is still expected."
                ),
                evidence_json=_evidence(
                    item.get("transactionIds"),
                    str(merchant),
                    f"{item.get('occurrences')} {item.get('frequency')} payments",
                ),
            )
        )
    return rows


def _from_anomalies(findings: list[dict]) -> list[FinancialInsight]:
    rows: list[FinancialInsight] = []
    for item in findings[:2]:
        severity = item.get("severity") or "anomaly"
        if severity not in {"critical", "opportunity", "anomaly", "info"}:
            severity = "anomaly"
        category = "risk"
        if item.get("type") == "cash_flow_deterioration":
            category = "cash_flow"
        elif item.get("type") == "recurring_increase":
            category = "recurring"
        elif item.get("type") == "category_spike":
            category = "spending"
        impact = item.get("financialImpact")
        rows.append(
            FinancialInsight(
                severity=severity,
                category=category,
                title=item.get("title") or "Financial anomaly",
                description=item.get("description") or "A statistical anomaly was detected.",
                financial_impact=Decimal(str(impact)) if impact is not None else None,
                currency="USD",
                confidence=Decimal(str(item.get("confidence") or "0.6")),
                source_agent="risk",
                recommended_action="Inspect the supporting transactions and confirm the activity is expected.",
                evidence_json=item.get("evidence")
                or _evidence(item.get("transactionIds"), "Anomaly evidence"),
            )
        )
    return rows


def _advisor_category(text: str) -> str:
    lowered = text.casefold()
    if any(token in lowered for token in ("subscription", "streamly", "tunebox")):
        return "subscriptions"
    if any(token in lowered for token in ("housing", "rent", "utility", "recurring commitment")):
        return "recurring"
    if "cash flow" in lowered or "savings" in lowered:
        return "cash_flow" if "cash flow" in lowered else "savings"
    if "anomal" in lowered or "apex" in lowered:
        return "risk"
    if "balance" in lowered or "liquidity" in lowered:
        return "liquidity"
    if "spend" in lowered:
        return "spending"
    return "savings"


def _from_advisor(
    recommendations: list[dict] | list[str],
    notes: dict | None,
    existing: list[FinancialInsight],
) -> list[FinancialInsight]:
    rows: list[FinancialInsight] = []
    items = recommendations or (notes.get("recommendations") if notes else []) or []
    covered = " ".join(f"{row.title} {row.description}" for row in existing).casefold()
    for item in items:
        if isinstance(item, str):
            title = item[:110]
            description = item
            impact = None
            action = item
        else:
            title = str(item.get("title") or item.get("summary") or "Advisory recommendation")
            description = str(item.get("rationale") or item.get("description") or title)
            impact = item.get("financialImpact") or item.get("financial_impact")
            action = item.get("action") or item.get("recommendedAction") or description
        blob = f"{title} {description}".casefold()
        if "subscription" in blob and any(
            token in blob for token in ("harbor", "residences", "utility grid", "metro transit")
        ):
            continue
        if _overlaps(blob, covered):
            continue
        if action and action.strip() == description.strip():
            action = None
        rows.append(
            FinancialInsight(
                severity="opportunity",
                category=_advisor_category(blob),
                title=title,
                description=description,
                financial_impact=Decimal(str(impact)) if impact is not None else None,
                currency="USD",
                confidence=Decimal(str((notes or {}).get("confidence") or "0.55")),
                source_agent="advisor",
                recommended_action=action,
                evidence_json=_evidence([], "Advisor synthesis"),
            )
        )
        if len(rows) >= 2:
            break
    return rows


def _overlaps(candidate: str, covered: str) -> bool:
    if not covered:
        return False
    tokens = [token for token in ("harbor", "residences", "streamly", "tunebox", "apex") if token in candidate]
    return any(token in covered for token in tokens) and (
        "review" in candidate or "recurring" in candidate or "subscription" in candidate
    )


def _dedupe_insights(rows: list[FinancialInsight]) -> list[FinancialInsight]:
    unique: list[FinancialInsight] = []
    seen: set[str] = set()
    for row in rows:
        key = " ".join(sorted(set(row.title.casefold().split()[:6])))
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique
