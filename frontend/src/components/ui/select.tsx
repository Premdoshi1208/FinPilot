import { cn } from "@/lib/cn";
import type { SelectHTMLAttributes } from "react";

type SelectProps = SelectHTMLAttributes<HTMLSelectElement> & {
  label?: string;
};

export function Select({ className, label, id, children, ...props }: SelectProps) {
  return (
    <div className="min-w-0">
      {label ? (
        <label htmlFor={id} className="mb-1.5 block text-[12px] font-medium text-secondary">
          {label}
        </label>
      ) : null}
      <select
        id={id}
        className={cn(
          "h-9 w-full appearance-none rounded-md border border-border bg-card bg-[length:12px] bg-[right_10px_center] bg-no-repeat px-3 pr-8 text-[13px] text-foreground shadow-xs outline-none transition-colors",
          "hover:border-strong focus-visible:border-accent",
          className,
        )}
        style={{
          backgroundImage: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%235b6470' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='6 9 12 15 18 9'/></svg>")`,
        }}
        {...props}
      >
        {children}
      </select>
    </div>
  );
}
