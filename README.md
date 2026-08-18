<div align="center">

# FinPilot AI

**An agentic personal CFO that calculates first, then explains.**

Import real activity. Compute cash flow, ratios, recurring charges, anomalies, and health in Python. Use LangGraph + Groq only to interpret those facts — never to invent the numbers.

[Features](#product) · [Architecture](#architecture) · [Agents](#multi-agent-graph) · [Quick start](#quick-start) · [API](#api)

[![Next.js](https://img.shields.io/badge/Next.js_16-black?style=flat-square&logo=nextdotjs)](https://nextjs.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-1B1B1F?style=flat-square)](https://github.com/langchain-ai/langgraph)
[![Groq](https://img.shields.io/badge/Groq-F55036?style=flat-square)](https://groq.com)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org)

</div>

---

FinPilot is financial intelligence software, not regulated advice. It does not sync banks, scrape usage to find “unused” subscriptions, or guarantee forecasts. Missing data stays empty. The product will not invent balances, insights, or AI answers.

## Product

A complete personal-finance command center: import a CSV, inspect the books, then run a specialist agent graph over deterministic facts.

| Surface | What you get |
| --- | --- |
| **Overview** | Net worth, cash available, monthly cash flow, and an explainable 0–100 health score |
| **Transactions** | Filtered, paginated ledger with merchant, category, account, and sign-correct amounts |
| **Analytics** | Income vs expenses, category mix, savings / expense / debt / recurring ratios |
| **AI Insights** | Recurring charges, statistical anomalies, and advisor recommendations with evidence |
| **Agent Center** | Live LangGraph run: supervisor → specialists → risk → advisor, streamed over SSE |
| **Ask FinPilot** | Grounded Q&A: overspending, period change, cash flow, affordability |
| **Data Sources** | CSV import with column mapping, plus optional current account balances |

### Why the numbers are trustworthy

Python and SQL own every dollar. Groq is used only for interpretation, prioritization, and conversation over a structured fact pack.

| Deterministic (always) | Probabilistic (optional Groq) |
| --- | --- |
| Balances, totals, and ratios | Spending / subscription / cash-flow narrative |
| Recurring-payment detection (≥3 similar outflows) | Risk ranking and advisor synthesis |
| Robust-z anomaly flags | Ask FinPilot answers with citations |
| Health score components + weights | Follow-up suggestions |
| 30 / 60 / 90-day cash-flow trajectory | — |

If `GROQ_API_KEY` is missing, the API still starts. Import, dashboard, transactions, analytics, and detectors keep working. Chat returns `503` (`ai_unavailable`). Agent runs still execute the graph with deterministic fallbacks.

## Architecture

```mermaid
flowchart LR
  subgraph Client
    UI[Next.js 16]
  end
  subgraph API
    FA[FastAPI]
    ENG[Financial engines]
    LG[LangGraph]
  end
  subgraph Data
    PG[(PostgreSQL 16)]
  end
  subgraph Model
    GQ[Groq]
  end

  CSV[Bank CSV] --> UI
  UI -->|REST + SSE| FA
  FA --> PG
  PG --> ENG
  ENG --> LG
  LG -->|facts only| GQ
  GQ --> UI
```

```text
CSV  →  Next.js  →  FastAPI  →  PostgreSQL
                         ↓
              Deterministic engines
                         ↓
              LangGraph supervisor
                         ↓
         Spending · Subscription · Cash Flow
                         ↓
                    Risk → Advisor
                         ↓
                      Groq
```

## Multi-agent graph

Specialists fan out in parallel after the supervisor. Risk and advisor stay sequential so recommendations are ranked, not duplicated.

```mermaid
flowchart TD
  R[Run Financial Analysis] --> S[Supervisor<br/>assemble facts]
  S --> SP[Spending Agent]
  S --> SU[Subscription Agent]
  S --> CF[Cash Flow Agent]
  SP --> RK[Risk Agent]
  SU --> RK
  CF --> RK
  RK --> AD[Advisor Agent]
  AD --> IN[Persisted insights]
```

| Agent | Role |
| --- | --- |
| **Supervisor** | Loads structured facts from the database and dispatches specialists |
| **Spending** | Category concentration, merchant behavior, period-over-period change |
| **Subscription** | Recurring digital / service charges, separate from rent and utilities |
| **Cash Flow** | Historical nets plus any 30 / 60 / 90-day trajectory |
| **Risk** | Prioritizes statistical anomalies and material outliers |
| **Advisor** | Synthesizes grounded, de-duplicated recommendations |

## Intelligence engines

Built so an LLM never has to do arithmetic.

- **Money layer** — `Decimal` throughout; display rounding happens at the edge
- **Financial engine** — monthly income, expenses, net, savings rate, reporting-month resolution
- **Analytics engine** — category mix, income vs expenses, ratio suite
- **Subscription detector** — merchant normalization, amount similarity, cadence (≥3 occurrences)
- **Anomaly detector** — median baselines, robust z-scores, category spikes; ignores trivial noise
- **Health score** — weighted 0–100: savings, expense ratio, cash-flow stability, recurring burden, anomaly risk, liquidity
- **Forecast** — short-horizon trajectory only when contiguous history exists; never infers a bank balance from transaction sums
- **Affordability** — purchase questions require a supplied cash balance; otherwise the product says it cannot answer
- **Chat intent** — classifies the question, attaches the right fact slice, and cites sources

## Tech stack

| Layer | Choice |
| --- | --- |
| UI | Next.js 16, React 19, TypeScript, Tailwind CSS 4, Recharts |
| API | FastAPI, Pydantic v2, Uvicorn |
| Agents | LangGraph, LangChain Groq |
| Data | PostgreSQL 16, SQLAlchemy 2, Alembic |
| Tests | pytest (engines, detectors, import, chat, API) |

## Quick start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker (for Postgres)

FinPilot maps Postgres to host port **5434** so it does not collide with other local databases on 5432 / 5433.

### 1. Clone

```bash
git clone https://github.com/Premdoshi1208/FinPilot.git
cd FinPilot
```

### 2. PostgreSQL

```bash
docker compose up -d postgres
docker compose ps
```

Expected mapping: `5434:5432`. Database `finpilot`, user `finpilot`.

### 3. Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Confirm DATABASE_URL points at 127.0.0.1:5434
alembic upgrade head
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

API: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) · health: `GET /health`

### 4. Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`. Prefer `127.0.0.1` over `localhost` — on some machines `localhost` resolves to IPv6 first, and another process may already own `*:8000`. If port 3000 is taken, Next.js serves FinPilot on the next free port (often `3001`).

### 5. Groq (optional, for chat + richer agent copy)

Add to `backend/.env` and restart the API:

```env
GROQ_API_KEY=<your key>
GROQ_MODEL=openai/gpt-oss-120b
```

Do not commit the key. The model ID is configurable.

## Demo flow

1. Open the app and go to **Data Sources**.
2. Upload a CSV and map Date / Merchant / Amount (Account and Category optional).
3. A sample file lives at [`backend/tests/fixtures/demo_activity.csv`](backend/tests/fixtures/demo_activity.csv) — it is a test fixture and is **not** loaded automatically.
4. Optionally save current account balances. FinPilot will not infer a bank balance from transaction sums.
5. **Overview** and **Transactions** show imported activity.
6. **Analytics** shows calculated charts and ratios.
7. **Agent Center** → **Run Financial Analysis** and watch live graph events.
8. **AI Insights** shows detector and advisor findings.
9. **Ask FinPilot** (with a Groq key): *“Where am I overspending?”* then *“Can I afford a $3,000 vacation next month?”*

## CSV format

Required mapped fields: `date`, `merchant`, `amount`. Optional: `account`, `category`, `description`.

| Kind | Accepted |
| --- | --- |
| Dates | `YYYY-MM-DD`, `MM/DD/YYYY`, `MM/DD/YY`, `YYYY/MM/DD` |
| Amounts | `123.45`, `-123.45`, `$123.45`, `-$123.45`, `1,234.56`, `$1,234.56`, `($123.45)` |

Sign convention: **positive amounts enter** the user's finances; **negative amounts leave**.

## API

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/health` | Liveness |
| `GET` | `/v1/data/status` | Connection state |
| `POST` | `/v1/data/import/csv` | Multipart file + JSON column mapping |
| `GET` / `PATCH` | `/v1/accounts` | Account balances |
| `GET` | `/v1/transactions` | Filtered, paginated |
| `GET` | `/v1/dashboard` | Overview contract |
| `GET` | `/v1/analytics` | Charts and ratios |
| `GET` | `/v1/insights` | Persisted findings |
| `GET` | `/v1/agents` | Agent statuses |
| `GET` | `/v1/agents/runs` | Recent runs |
| `GET` | `/v1/agents/events` | Recent events |
| `GET` | `/v1/agents/events/stream` | Server-sent events |
| `POST` | `/v1/agents/run` | Start LangGraph analysis |
| `POST` | `/v1/chat` | Ask FinPilot · `503` without Groq |

Interactive docs: `/docs` while the API is running.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest
```

Coverage includes CSV parsing and replace-import, financial and analytics engines, subscription and anomaly detectors, health score, chat intent, and API contracts.

## Repository layout

```text
FinPilot/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph supervisor + specialists
│   │   ├── api/routes/      # Versioned HTTP surface
│   │   ├── models/          # SQLAlchemy
│   │   ├── schemas/         # Pydantic contracts
│   │   └── services/        # Deterministic engines
│   ├── alembic/             # Migrations
│   ├── tests/
│   └── main.py
├── frontend/
│   └── src/
│       ├── app/             # Overview, ledger, analytics, insights, agents, ask, data
│       ├── components/
│       └── hooks/
├── docker-compose.yml       # Local PostgreSQL on :5434
└── README.md
```

## Production notes

- Keep secrets in environment variables. Never commit `.env`.
- Restrict CORS to the real frontend origin outside development.
- Enforce CSV size / type limits and pagination caps.
- Use Alembic for every schema change.
- Do not log API keys, database passwords, or raw CSV contents.
- Recalibrate the Groq model ID as providers deprecate older models.

This system is not a bank connection, tax engine, or licensed advisor.

---

<div align="center">

Built as a personal financial intelligence platform. Calculate in code. Interpret with agents.

[github.com/Premdoshi1208/FinPilot](https://github.com/Premdoshi1208/FinPilot)

</div>
