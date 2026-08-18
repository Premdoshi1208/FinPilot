import { cn } from "@/lib/cn";
import { EMPTY_METRIC } from "@/lib/constants";
import { formatMoney } from "@/lib/format";

export function Amount({
  value,
  currency = "USD",
  className,
  signed = true,
}: {
  value: number | null | undefined;
  currency?: string;
  className?: string;
  signed?: boolean;
}) {
  if (value === null || value === undefined) {
    return <span className={cn("tabular text-secondary", className)}>{EMPTY_METRIC}</span>;
  }

  const tone = !signed
    ? "text-foreground"
    : value > 0
      ? "text-positive"
      : value < 0
        ? "text-negative"
        : "text-foreground";

  return (
    <span className={cn("tabular font-medium", tone, className)}>
      {formatMoney(value, currency)}
    </span>
  );
}
