import { cn } from "@/lib/cn";
import type { HTMLAttributes } from "react";

type Tone = "neutral" | "accent" | "positive" | "negative" | "warning" | "info";

const tones: Record<Tone, string> = {
  neutral: "border-border bg-elevated text-muted",
  accent: "border-border bg-[var(--info-muted)] text-accent",
  positive: "border-transparent bg-positive-muted text-positive",
  negative: "border-transparent bg-negative-muted text-negative",
  warning: "border-transparent bg-warning-muted text-warning",
  info: "border-transparent bg-info-muted text-info",
};

export function Badge({
  tone = "neutral",
  className,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { tone?: Tone }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-medium",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}
