import { apiClient, subscribeSse } from "@/lib/api/client";
import type {
  Account,
  AccountBalanceUpdate,
  Agent,
  AgentEvent,
  AgentRun,
  AnalyticsSummary,
  ChatRequest,
  ChatResponse,
  CsvImportResult,
  DashboardSummary,
  DataStatus,
  FinancialInsight,
  HealthResponse,
  Paginated,
  Transaction,
  TransactionQuery,
} from "@/lib/api/types";

type SignalOpts = { signal?: AbortSignal };

export const endpoints = {
  health(options?: SignalOpts) {
    return apiClient.get<HealthResponse>("/health", options);
  },
  dataStatus(options?: SignalOpts) {
    return apiClient.get<DataStatus>("/v1/data/status", options);
  },
  dashboard(options?: SignalOpts) {
    return apiClient.get<DashboardSummary>("/v1/dashboard", options);
  },
  transactions(query?: TransactionQuery, options?: SignalOpts) {
    return apiClient.get<Paginated<Transaction>>("/v1/transactions", {
      ...options,
      params: {
        search: query?.search,
        category: query?.category,
        accountId: query?.accountId,
        from: query?.from,
        to: query?.to,
        status: query?.status,
        page: query?.page,
        pageSize: query?.pageSize,
      },
    });
  },
  analytics(options?: SignalOpts) {
    return apiClient.get<AnalyticsSummary>("/v1/analytics", options);
  },
  insights(options?: SignalOpts) {
    return apiClient.get<FinancialInsight[]>("/v1/insights", options);
  },
  agents(options?: SignalOpts) {
    return apiClient.get<Agent[]>("/v1/agents", options);
  },
  agentRuns(options?: SignalOpts) {
    return apiClient.get<AgentRun[]>("/v1/agents/runs", options);
  },
  agentEvents(query?: { runId?: string }, options?: SignalOpts) {
    return apiClient.get<AgentEvent[]>("/v1/agents/events", {
      ...options,
      params: { runId: query?.runId },
    });
  },
  runAgents(options?: SignalOpts) {
    return apiClient.post<AgentRun>("/v1/agents/run", {}, { ...options, timeoutMs: 20000 });
  },
  subscribeAgentEvents(runId: string | undefined, onMessage: (event: AgentEvent) => void, onError?: Parameters<typeof subscribeSse<AgentEvent>>[2]) {
    const path = runId ? `/v1/agents/events/stream?runId=${encodeURIComponent(runId)}` : "/v1/agents/events/stream";
    return subscribeSse<AgentEvent>(path, onMessage, onError);
  },
  chat(body: ChatRequest, options?: SignalOpts) {
    return apiClient.post<ChatResponse>("/v1/chat", body, { ...options, timeoutMs: 90000 });
  },
  importCsv(
    file: File,
    mapping: Record<string, string | undefined>,
    options?: SignalOpts & { mode?: "append" | "replace"; preserveBalances?: boolean },
  ) {
    const { mode, preserveBalances, ...requestOptions } = options ?? {};
    const form = new FormData();
    form.append("file", file);
    form.append("mapping", JSON.stringify(mapping));
    form.append("mode", mode ?? "append");
    form.append("preserve_balances", preserveBalances ? "true" : "false");
    return apiClient.postForm<CsvImportResult>("/v1/data/import/csv", form, {
      ...requestOptions,
      timeoutMs: 60000,
    });
  },
  accounts(options?: SignalOpts) {
    return apiClient.get<Account[]>("/v1/accounts", options);
  },
  updateAccount(accountId: string, body: AccountBalanceUpdate, options?: SignalOpts) {
    return apiClient.patch<Account>(`/v1/accounts/${accountId}`, body, options);
  },
};
