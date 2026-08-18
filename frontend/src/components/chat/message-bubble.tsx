import { Badge } from "@/components/ui/badge";
import { SafeMarkdown } from "@/components/ui/safe-markdown";
import { cn } from "@/lib/cn";
import type { ChatMessage } from "@/lib/api";

export function MessageBubble({
  message,
  onFollowUp,
}: {
  message: ChatMessage;
  onFollowUp?: (value: string) => void;
}) {
  const alignment =
    message.role === "user" ? "ml-auto" : message.role === "system" ? "mx-auto" : "mr-auto";

  return (
    <article
      className={cn(
        "max-w-[40rem] rounded-md border px-4 py-3",
        message.role === "user"
          ? "border-accent/20 bg-[var(--info-muted)]"
          : message.role === "system"
            ? "border-border bg-elevated text-center"
            : "border-border bg-elevated",
        alignment,
      )}
    >
      <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-muted">
        {message.role === "tool" ? "Agent activity" : message.role}
      </p>
      {message.role === "assistant" ? (
        <div className="mt-1.5">
          <SafeMarkdown content={message.content} />
        </div>
      ) : (
        <p className="mt-1.5 whitespace-pre-wrap text-[13px] leading-relaxed text-foreground">
          {message.content}
        </p>
      )}

      {message.breakdown ? (
        <div className="mt-3 rounded-md border border-border bg-card p-3">
          <p className="text-[12px] font-medium">{message.breakdown.title}</p>
          <dl className="mt-2 space-y-1">
            {message.breakdown.rows.map((row) => (
              <div key={row.label} className="flex justify-between gap-4 text-[12px]">
                <dt className="text-muted">{row.label}</dt>
                <dd className="tabular text-foreground">{row.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      ) : null}

      {message.citations && message.citations.length > 0 ? (
        <div className="mt-3">
          <p className="text-[11px] font-medium text-muted">Based on</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {message.citations.map((citation) => (
              <Badge key={citation.label}>{citation.label}</Badge>
            ))}
          </div>
        </div>
      ) : null}

      {message.followUps && message.followUps.length > 0 && onFollowUp ? (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {message.followUps.slice(0, 4).map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => onFollowUp(item)}
              className="rounded-md border border-border bg-card px-2.5 py-1 text-[12px] text-secondary hover:border-strong hover:bg-card-hover hover:text-foreground"
            >
              {item}
            </button>
          ))}
        </div>
      ) : null}
    </article>
  );
}
