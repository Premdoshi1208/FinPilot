export type IsoDateString = string;
export type CurrencyCode = string;

export type Account = {
  id: string;
  name: string;
  type: string;
  institution?: string;
  currency: CurrencyCode;
  mask?: string;
  currentBalance?: number | null;
  availableBalance?: number | null;
  balanceAsOf?: IsoDateString | null;
};

export type TransactionStatus = "posted" | "pending" | "cleared";

export type Transaction = {
  id: string;
  date: IsoDateString;
  merchant: string;
  description?: string;
  accountId: string;
  accountName?: string;
  category?: string;
  amount: number;
  currency: CurrencyCode;
  status: TransactionStatus;
};

export type MetricValue = {
  value: number | null;
  currency?: CurrencyCode;
  asOf?: IsoDateString;
  context?: string | null;
};

export type HealthDimension = {
  id: string;
  label: string;
  score?: number | null;
  rating: string;
  reason: string;
  weight?: number | null;
};

export type CashFlowPoint = {
  date: IsoDateString;
  balance: number;
  forecast?: boolean;
};

export type DashboardSummary = {
  netWorth: MetricValue;
  cashAvailable: MetricValue;
  monthlyCashFlow: MetricValue;
  financialHealth: MetricValue;
  cashFlow: CashFlowPoint[];
  recentTransactions: Transaction[];
  insights: FinancialInsight[];
  agents: Agent[];
  healthBreakdown?: HealthDimension[];
  savingsRate?: number | null;
};

export type SpendingCategory = {
  category: string;
  amount: number;
  share?: number;
  previousAmount?: number;
};

export type MonthlyFlow = {
  period: string;
  income: number;
  expenses: number;
};

export type SpendingTrendPoint = {
  date: IsoDateString;
  amount: number;
};

export type CategoryBreakdownRow = {
  category: string;
  thisMonth: number;
  previousMonth: number;
  change: number;
  share: number;
};

export type FinancialRatios = {
  savingsRate: number | null;
  expenseRatio: number | null;
  debtRatio: number | null;
  recurringExpenseRatio: number | null;
  subscriptionRatio?: number | null;
  recurringCommitmentsMonthly?: number | null;
  subscriptionMonthly?: number | null;
};

export type AnalyticsSummary = {
  spendingByCategory: SpendingCategory[];
  incomeVsExpenses: MonthlyFlow[];
  spendingTrend: SpendingTrendPoint[];
  categoryBreakdown: CategoryBreakdownRow[];
  ratios: FinancialRatios;
};

export type InsightSeverity = "critical" | "opportunity" | "anomaly" | "info";
export type InsightCategory =
  | "subscriptions"
  | "cash_flow"
  | "spending"
  | "risk"
  | "general"
  | "recurring"
  | "savings"
  | "liquidity"
  | "data_quality";

export type InsightEvidence = {
  label: string;
  detail?: string;
  transactionIds?: string[];
};

export type FinancialInsight = {
  id: string;
  severity: InsightSeverity;
  category: InsightCategory;
  title: string;
  description: string;
  financialImpact?: number | null;
  currency?: CurrencyCode;
  confidence?: number | null;
  sourceAgent: string;
  evidence?: InsightEvidence[];
  timestamp: IsoDateString;
  recommendedAction?: string;
};

export type AgentId =
  | "supervisor"
  | "spending"
  | "subscription"
  | "cash_flow"
  | "risk"
  | "advisor"
  | string;

export type AgentLifecycleStatus =
  | "waiting"
  | "idle"
  | "queued"
  | "running"
  | "completed"
  | "failed";

export type Agent = {
  id: AgentId;
  name: string;
  status: AgentLifecycleStatus;
  lastRunAt?: IsoDateString | null;
  lastDurationMs?: number | null;
};

export type AgentRun = {
  id: string;
  status: "queued" | "running" | "completed" | "failed";
  startedAt?: IsoDateString;
  completedAt?: IsoDateString;
  agents?: string[];
};

export type AgentEvent = {
  runId: string;
  agent: string;
  status: "queued" | "running" | "completed" | "failed";
  message?: string;
  timestamp: string;
};

export type ChatRole = "user" | "assistant" | "system" | "tool";

export type ChatCitation = {
  label: string;
  source?: string;
};

export type ChatBreakdown = {
  title: string;
  rows: { label: string; value: string }[];
};

export type AgentTraceStep = {
  agent: string;
  status: "queued" | "running" | "completed" | "failed";
  message?: string;
};

export type ChatMessage = {
  id: string;
  role: ChatRole;
  content: string;
  createdAt: string;
  citations?: ChatCitation[];
  breakdown?: ChatBreakdown;
  traces?: AgentTraceStep[];
  streaming?: boolean;
  followUps?: string[];
};

export type ChatRequest = {
  message: string;
  conversationId?: string;
};

export type ChatResponse = {
  conversationId: string;
  message: ChatMessage;
};

export type DataConnectionState =
  | "disconnected"
  | "connected"
  | "importing"
  | "error";

export type DataStatus = {
  connected: boolean;
  state: DataConnectionState;
  sourceCount: number;
  lastImportAt?: IsoDateString | null;
  message?: string;
  aiAvailable?: boolean;
};

export type CsvImportError = {
  row: number;
  message: string;
};

export type CsvImportMode = "append" | "replace";

export type CsvImportResult = {
  imported: number;
  skippedDuplicates: number;
  failed: number;
  errors: CsvImportError[];
  mode?: CsvImportMode;
  removedTransactions?: number;
  removedAccounts?: number;
  clearedInsights?: number;
  clearedAgentRuns?: number;
  clearedAgentEvents?: number;
};

export type AccountBalanceUpdate = {
  currentBalance?: number | null;
  availableBalance?: number | null;
  balanceAsOf?: IsoDateString | null;
};

export type Paginated<T> = {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
};

export type TransactionQuery = {
  search?: string;
  category?: string;
  accountId?: string;
  from?: string;
  to?: string;
  status?: TransactionStatus | "all";
  page?: number;
  pageSize?: number;
};

export type HealthResponse = {
  status: string;
};
