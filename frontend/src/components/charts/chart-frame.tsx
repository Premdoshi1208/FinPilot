import { EmptyState } from "@/components/ui/empty-state";
import { cn } from "@/lib/cn";
import type { ReactNode } from "react";

export function ChartFrame({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("relative min-h-[18rem] flex-1 bg-dashboard-grid", className)}>
      <div
        className="pointer-events-none absolute inset-y-6 left-6 w-px bg-border"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute inset-x-6 bottom-6 h-px bg-border"
        aria-hidden="true"
      />
      <div className="relative z-10 flex h-full min-h-[18rem] flex-col">{children}</div>
    </div>
  );
}

export function ChartEmpty({
  icon,
  title,
  description,
}: {
  icon: ReactNode;
  title: string;
  description: string;
}) {
  return (
    <ChartFrame>
      <EmptyState icon={icon} title={title} description={description} className="flex-1" />
    </ChartFrame>
  );
}
