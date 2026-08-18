import { AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";

export function ErrorState({
  title = "Unable to reach FinPilot API",
  description = "The frontend is running, but the financial intelligence service is currently unavailable.",
  onRetry,
  className,
}: {
  title?: string;
  description?: string;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center px-6 py-10 text-center",
        className,
      )}
      role="alert"
    >
      <span className="flex size-10 items-center justify-center rounded-md border border-border bg-elevated text-secondary shadow-xs">
        <AlertCircle className="size-4" strokeWidth={1.75} aria-hidden="true" />
      </span>
      <p className="mt-4 text-[14px] font-medium text-foreground">{title}</p>
      <p className="mt-1.5 max-w-sm text-[12px] leading-relaxed text-muted">
        {description}
      </p>
      {onRetry ? (
        <Button className="mt-4" onClick={onRetry} size="sm">
          Retry
        </Button>
      ) : null}
    </div>
  );
}
