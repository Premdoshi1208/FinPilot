import type { ReactNode } from "react";
import { EmptyState } from "@/components/ui/empty-state";
import { StatusDot } from "@/components/ui/status-dot";
import { AGENT_CATALOG } from "@/lib/constants";
import { formatDate } from "@/lib/format";
import type { AgentEvent } from "@/lib/api";

const EVENT_TONE = {
  queued: "neutral",
  running: "ready",
  completed: "positive",
  failed: "negative",
} as const;

export function AgentTimeline({
  events,
  emptyIcon,
}: {
  events: AgentEvent[];
  emptyIcon?: ReactNode;
}) {
  if (events.length === 0) {
    return (
      <EmptyState
        className="py-12"
        icon={emptyIcon}
        title="No agent runs yet"
        description="Queued, running, completed, and failed events will appear in this timeline when the agent system executes."
      />
    );
  }

  return (
    <ol className="space-y-0 divide-y divide-border">
      {events.map((event, index) => (
        <li key={`${event.runId}-${event.agent}-${event.timestamp}-${index}`} className="flex gap-4 px-5 py-3.5">
          <StatusDot tone={EVENT_TONE[event.status]} className="mt-1.5" />
          <div className="min-w-0 flex-1">
            <p className="text-[13px] font-medium">
              {agentLabel(event.agent)}
              <span className="ml-2 font-normal capitalize text-muted">{event.status}</span>
            </p>
            {event.message ? (
              <p className="mt-0.5 text-[12px] text-secondary">{event.message}</p>
            ) : null}
          </div>
          <time className="shrink-0 text-[12px] text-muted" dateTime={event.timestamp}>
            {formatDate(event.timestamp)}
          </time>
        </li>
      ))}
    </ol>
  );
}

function agentLabel(id: string): string {
  if (id === "supervisor") return "Supervisor";
  return AGENT_CATALOG.find((agent) => agent.id === id)?.name ?? id;
}
