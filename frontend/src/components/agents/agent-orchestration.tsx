import { StatusDot } from "@/components/ui/status-dot";
import { AGENT_CATALOG } from "@/lib/constants";
import type { Agent, AgentLifecycleStatus } from "@/lib/api";

export function AgentOrchestration({ agents = [] }: { agents?: Agent[] }) {
  const byId = new Map(agents.map((agent) => [agent.id, agent]));
  const specialists = AGENT_CATALOG.filter(
    (agent) => agent.id === "spending" || agent.id === "subscription" || agent.id === "cash_flow",
  );
  const risk = AGENT_CATALOG.find((agent) => agent.id === "risk");
  const advisor = AGENT_CATALOG.find((agent) => agent.id === "advisor");
  const supervisor = byId.get("supervisor");

  return (
    <div className="overflow-x-auto px-4 py-8 sm:px-6">
      <div className="mx-auto flex min-w-[640px] flex-col items-center">
        <OrchestrationNode
          title="Supervisor"
          subtitle={statusLabel(supervisor?.status)}
          status={supervisor?.status}
        />
        <Connector />
        <div className="relative w-full max-w-3xl">
          <div className="absolute left-[16.6%] right-[16.6%] top-0 h-px bg-border" aria-hidden="true" />
          <div className="grid grid-cols-3 gap-4">
            {specialists.map((agent) => {
              const live = byId.get(agent.id);
              return (
                <div key={agent.id} className="flex flex-col items-center">
                  <span className="h-4 w-px bg-border" aria-hidden="true" />
                  <OrchestrationNode
                    title={agent.name}
                    subtitle={statusLabel(live?.status)}
                    status={live?.status}
                  />
                  <span className="h-4 w-px bg-border" aria-hidden="true" />
                </div>
              );
            })}
          </div>
          <div className="absolute bottom-0 left-[16.6%] right-[16.6%] h-px bg-border" aria-hidden="true" />
        </div>
        <span className="h-4 w-px bg-border" aria-hidden="true" />
        {risk ? (
          <OrchestrationNode
            title={risk.name}
            subtitle={statusLabel(byId.get(risk.id)?.status)}
            status={byId.get(risk.id)?.status}
          />
        ) : null}
        <Connector />
        {advisor ? (
          <OrchestrationNode
            title={advisor.name}
            subtitle={statusLabel(byId.get(advisor.id)?.status)}
            status={byId.get(advisor.id)?.status}
          />
        ) : null}
      </div>
    </div>
  );
}

function statusLabel(status?: AgentLifecycleStatus) {
  if (!status || status === "waiting" || status === "idle") return "Waiting";
  if (status === "queued") return "Queued";
  if (status === "running") return "Running";
  if (status === "completed") return "Completed";
  if (status === "failed") return "Failed";
  return status;
}

function Connector() {
  return <span className="h-6 w-px bg-border" aria-hidden="true" />;
}

function OrchestrationNode({
  title,
  subtitle,
  status,
}: {
  title: string;
  subtitle: string;
  status?: AgentLifecycleStatus;
}) {
  const tone =
    status === "failed"
      ? "negative"
      : status === "completed"
        ? "positive"
        : status === "running"
          ? "ready"
          : "neutral";

  return (
    <div className="w-full max-w-[11.5rem] rounded-md border border-border bg-elevated px-3 py-3 text-center shadow-xs">
      <div className="flex items-center justify-center gap-2">
        <StatusDot tone={tone} />
        <p className="text-[13px] font-semibold tracking-tight">{title}</p>
      </div>
      <p className="mt-1.5 text-[11px] text-muted">{subtitle}</p>
    </div>
  );
}
