"use client";

import { useEffect, useMemo, useState } from "react";
import { Clock, Play } from "lucide-react";
import { AgentCard } from "@/components/agents/agent-card";
import { AgentOrchestration } from "@/components/agents/agent-orchestration";
import { AgentTimeline } from "@/components/agents/agent-timeline";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { AgentSkeleton } from "@/components/ui/skeleton";
import { apiErrorCopy, endpoints, isApiError, type AgentEvent, type AgentLifecycleStatus } from "@/lib/api";
import { useAgentEvents, useAgents } from "@/hooks/use-agents";
import { AGENT_CATALOG } from "@/lib/constants";
import { useDataStatusContext } from "@/components/providers/data-status-provider";

export function AgentsView() {
  const agentsQuery = useAgents();
  const eventsQuery = useAgentEvents();
  const { data: dataStatus } = useDataStatusContext();
  const [liveEvents, setLiveEvents] = useState<AgentEvent[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const refetchAgents = agentsQuery.refetch;
  const refetchEvents = eventsQuery.refetch;

  useEffect(() => {
    if (!runId) return;
    return endpoints.subscribeAgentEvents(runId, (event) => {
      setLiveEvents((current) => [...current, event]);
      if (event.agent === "advisor" && (event.status === "completed" || event.status === "failed")) {
        setPending(false);
        refetchAgents();
        refetchEvents();
      }
    });
  }, [runId, refetchAgents, refetchEvents]);

  const events = useMemo(() => {
    if (liveEvents.length > 0) return liveEvents;
    return eventsQuery.data ?? [];
  }, [eventsQuery.data, liveEvents]);

  const analysisComplete = liveEvents.some(
    (event) => event.agent === "advisor" && (event.status === "completed" || event.status === "failed"),
  );
  const running = pending || (Boolean(runId) && !analysisComplete);

  async function runAnalysis() {
    setRunError(null);
    setPending(true);
    setLiveEvents([]);
    try {
      const run = await endpoints.runAgents();
      setRunId(run.id);
    } catch (reason) {
      setRunError(isApiError(reason) ? reason.message : "Unable to start financial analysis.");
      setPending(false);
    }
  }

  const liveById = new Map((agentsQuery.data ?? []).map((agent) => [agent.id, agent]));
  for (const event of liveEvents) {
    const previous = liveById.get(event.agent);
    liveById.set(event.agent, {
      id: event.agent,
      name: previous?.name ?? event.agent,
      status: event.status as AgentLifecycleStatus,
      lastRunAt: event.timestamp,
      lastDurationMs: previous?.lastDurationMs,
    });
  }

  return (
    <>
      <PageHeader
        title="Agent Center"
        description="Run FinPilot's LangGraph workflow and observe specialist agents as they analyze your finances."
      />

      <Card>
        <CardHeader
          title="Orchestration"
          description="Supervisor gathers facts, specialists run in parallel, then risk and advisor synthesize."
          action={
            <Button variant="primary" onClick={() => void runAnalysis()} disabled={running}>
              <Play className="size-3.5" strokeWidth={1.75} aria-hidden="true" />
              {running ? "Running analysis…" : "Run Financial Analysis"}
            </Button>
          }
        />
        <AgentOrchestration agents={[...liveById.values()]} />
      </Card>

      {dataStatus && dataStatus.aiAvailable === false ? (
        <p className="text-[13px] text-secondary">
          AI interpretation is limited until GROQ_API_KEY is configured. Deterministic detectors still run.
        </p>
      ) : null}
      {runError ? (
        <p className="text-[13px] text-negative" role="alert">
          {runError}
        </p>
      ) : null}

      {agentsQuery.error ? (
        <ErrorState
          title={apiErrorCopy(agentsQuery.error).title}
          description={apiErrorCopy(agentsQuery.error).description}
          onRetry={agentsQuery.refetch}
        />
      ) : (
        <section
          aria-label="Specialized agents"
          className="grid grid-cols-1 gap-3 lg:grid-cols-2 xl:grid-cols-3"
        >
          {agentsQuery.loading
            ? AGENT_CATALOG.map((agent) => <AgentSkeleton key={agent.id} />)
            : AGENT_CATALOG.map((agent) => {
                const live = liveById.get(agent.id);
                return (
                  <AgentCard
                    key={agent.id}
                    name={agent.name}
                    purpose={agent.purpose}
                    status={live?.status ?? "waiting"}
                    lastRunAt={live?.lastRunAt}
                    lastDurationMs={live?.lastDurationMs}
                  />
                );
              })}
        </section>
      )}

      <Card>
        <CardHeader
          title="Agent activity"
          description="Events are recorded as the graph executes. They are not simulated in the browser."
        />
        {eventsQuery.error && liveEvents.length === 0 ? (
          <ErrorState
            title={apiErrorCopy(eventsQuery.error).title}
            description={apiErrorCopy(eventsQuery.error).description}
            onRetry={eventsQuery.refetch}
          />
        ) : (
          <AgentTimeline
            events={events}
            emptyIcon={<Clock className="size-4 text-secondary" strokeWidth={1.75} />}
          />
        )}
      </Card>
    </>
  );
}
