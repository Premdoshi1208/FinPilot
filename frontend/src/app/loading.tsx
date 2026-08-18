import { MetricCardSkeleton, ChartSkeleton, TableSkeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="flex flex-col gap-6">
      <div className="border-b border-border pb-6">
        <div className="skeleton h-3 w-40 rounded-md" />
        <div className="skeleton mt-3 h-8 w-48 rounded-md" />
        <div className="skeleton mt-3 h-4 w-96 max-w-full rounded-md" />
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCardSkeleton />
        <MetricCardSkeleton />
        <MetricCardSkeleton />
        <MetricCardSkeleton />
      </div>
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <div className="surface-card">
          <ChartSkeleton />
        </div>
        <div className="surface-card">
          <TableSkeleton rows={5} />
        </div>
      </div>
    </div>
  );
}
