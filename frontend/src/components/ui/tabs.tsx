"use client";

import { cn } from "@/lib/cn";
import type { ReactNode } from "react";

export function Tabs({
  value,
  onChange,
  items,
}: {
  value: string;
  onChange: (value: string) => void;
  items: readonly { id: string; label: string }[];
}) {
  return (
    <div
      role="tablist"
      aria-label="Filters"
      className="flex flex-wrap gap-1 rounded-md border border-border bg-elevated p-1"
    >
      {items.map((item) => {
        const selected = item.id === value;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => onChange(item.id)}
            className={cn(
              "rounded-[6px] px-2.5 py-1.5 text-[12px] font-medium transition-colors",
              selected
                ? "bg-card text-foreground shadow-xs"
                : "text-muted hover:text-foreground",
            )}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}

export function TabPanel({
  hidden,
  children,
}: {
  hidden: boolean;
  children: ReactNode;
}) {
  if (hidden) return null;
  return <div role="tabpanel">{children}</div>;
}
