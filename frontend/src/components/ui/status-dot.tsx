import { cn } from "@/lib/cn";

type Tone = "neutral" | "ready" | "positive" | "negative" | "warning";

const tones: Record<Tone, string> = {
  neutral: "bg-muted",
  ready: "bg-accent",
  positive: "bg-positive",
  negative: "bg-negative",
  warning: "bg-warning",
};

export function StatusDot({
  tone = "neutral",
  className,
  label,
}: {
  tone?: Tone;
  className?: string;
  label?: string;
}) {
  return (
    <span
      className={cn("size-1.5 shrink-0 rounded-full", tones[tone], className)}
      aria-hidden={!label}
      aria-label={label}
      role={label ? "img" : undefined}
    />
  );
}
