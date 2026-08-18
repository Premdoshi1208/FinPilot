export const PRODUCT_NAME = "FinPilot";
export const PRODUCT_TAGLINE = "AI Financial Intelligence";

export const NAV_PRIMARY = [
  { href: "/", label: "Overview", icon: "overview" },
  { href: "/transactions", label: "Transactions", icon: "transactions" },
  { href: "/analytics", label: "Analytics", icon: "analytics" },
  { href: "/insights", label: "AI Insights", icon: "insights" },
  { href: "/agents", label: "Agent Center", icon: "agents" },
  { href: "/ask", label: "Ask FinPilot", icon: "ask" },
] as const;

export const NAV_SECONDARY = [
  { href: "/data", label: "Data Sources", icon: "data" },
] as const;

export type NavIconId =
  | (typeof NAV_PRIMARY)[number]["icon"]
  | (typeof NAV_SECONDARY)[number]["icon"];

export const AGENT_CATALOG = [
  {
    id: "spending",
    name: "Spending Agent",
    purpose:
      "Analyzes category spending, merchant behavior, and period-over-period changes.",
  },
  {
    id: "subscription",
    name: "Subscription Agent",
    purpose:
      "Identifies digital and service subscriptions, separate from rent and utilities.",
  },
  {
    id: "cash_flow",
    name: "Cash Flow Agent",
    purpose:
      "Analyzes historical cash flow and generates future balance projections.",
  },
  {
    id: "risk",
    name: "Risk Agent",
    purpose:
      "Detects anomalies, unusual transactions, and potential financial risks.",
  },
  {
    id: "advisor",
    name: "Advisor Agent",
    purpose:
      "Combines outputs from specialized agents into prioritized financial recommendations.",
  },
] as const;

export const KPI_DEFINITIONS = [
  {
    id: "netWorth",
    label: "Net Worth",
    icon: "netWorth",
  },
  {
    id: "cashAvailable",
    label: "Cash Available",
    icon: "cash",
  },
  {
    id: "monthlyCashFlow",
    label: "Monthly Cash Flow",
    icon: "cashFlow",
  },
  {
    id: "financialHealth",
    label: "Financial Health",
    icon: "health",
  },
] as const;

export const RATIO_DEFINITIONS = [
  { id: "savingsRate", label: "Savings Rate" },
  { id: "expenseRatio", label: "Expense Ratio" },
  { id: "debtRatio", label: "Debt Ratio" },
  { id: "recurringExpenseRatio", label: "Recurring Commitments" },
] as const;

export const INSIGHT_FILTERS = [
  { id: "all", label: "All" },
  { id: "critical", label: "Critical" },
  { id: "opportunities", label: "Opportunities" },
  { id: "anomalies", label: "Anomalies" },
  { id: "subscriptions", label: "Subscriptions" },
  { id: "recurring", label: "Recurring" },
  { id: "cash_flow", label: "Cash Flow" },
] as const;

export const CHAT_SUGGESTIONS = [
  "Where am I overspending?",
  "What recurring expenses should I review?",
  "What is affecting my cash flow?",
  "Can I afford a major purchase?",
  "How can I improve my savings rate?",
] as const;

export const CSV_TARGET_FIELDS = [
  { id: "date", label: "Date" },
  { id: "merchant", label: "Merchant / Description" },
  { id: "amount", label: "Amount" },
  { id: "account", label: "Account" },
  { id: "category", label: "Category" },
] as const;

export type CsvTargetFieldId = (typeof CSV_TARGET_FIELDS)[number]["id"];

export const TRANSACTION_COLUMNS = [
  "Date",
  "Merchant",
  "Account",
  "Category",
  "Amount",
  "Status",
] as const;

export const EMPTY_METRIC = "—";
