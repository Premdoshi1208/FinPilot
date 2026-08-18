import { StatusDot } from "@/components/ui/status-dot";
import { EMPTY_METRIC } from "@/lib/constants";
import { formatDate, formatDuration } from "@/lib/format";
import type { AgentLifecycleStatus } from "@/lib/api";

const STATUS_COPY: Record<AgentLifecycleStatus, string> = {
  waiting: "Waiting for data",
  idle: "Waiting for data",
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
};

export function AgentCard({
  name,
  purpose,
  status,
  lastRunAt,
  lastDurationMs,
}: {
  name: string;
  purpose: string;
  status: AgentLifecycleStatus;
  lastRunAt?: string | null;
  lastDurationMs?: number | null;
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
    <article className="surface-card flex h-full flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[15px] font-semibold tracking-tight">{name}</h2>
        <span className="inline-flex items-center gap-1.5 text-[12px] text-muted">
          <StatusDot tone={tone} />
          {STATUS_COPY[status]}
        </span>
      </div>
      <p className="mt-2 flex-1 text-[13px] leading-relaxed text-secondary">{purpose}</p>
      <dl className="mt-4 grid grid-cols-3 gap-3 border-t border-border pt-3 text-[12px]">
        <div>
          <dt className="text-muted">Status</dt>
          <dd className="mt-1 text-foreground">{STATUS_COPY[status]}</dd>
        </div>
        <div>
          <dt className="text-muted">Last run</dt>
          <dd className="mt-1 text-foreground">{lastRunAt ? formatDate(lastRunAt) : EMPTY_METRIC}</dd>
        </div>
        <div>
          <dt className="text-muted">Duration</dt>
          <dd className="mt-1 text-foreground">{formatDuration(lastDurationMs)}</dd>
        </div>
      </dl>
    </article>
  );
}
