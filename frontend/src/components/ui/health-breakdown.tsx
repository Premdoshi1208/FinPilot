"use client";

import { useState } from "react";
import type { HealthDimension } from "@/lib/api";

export function HealthBreakdown({
  value,
  band,
  components,
}: {
  value: number | null | undefined;
  band?: string | null;
  components: HealthDimension[];
}) {
  const [open, setOpen] = useState(false);
  if (!components.length) return null;

  return (
    <div>
      <button
        type="button"
        className="text-[11px] font-medium text-accent hover:underline"
        onClick={() => setOpen((current) => !current)}
        aria-expanded={open}
      >
        {open ? "Hide breakdown" : "View breakdown"}
      </button>
      {open ? (
        <dl className="mt-3 space-y-2 border-t border-border pt-3">
          {value != null ? (
            <p className="text-[12px] text-secondary">
              {Math.round(value)} / 100{band ? ` · ${band}` : ""}
            </p>
          ) : null}
          {components.map((item) => (
            <div key={item.id} className="flex items-start justify-between gap-3">
              <div>
                <dt className="text-[12px] font-medium text-foreground">{item.label}</dt>
                <dd className="mt-0.5 text-[11px] leading-relaxed text-muted">{item.reason}</dd>
              </div>
              <span className="shrink-0 text-[11px] text-secondary">{item.rating}</span>
            </div>
          ))}
        </dl>
      ) : null}
    </div>
  );
}
