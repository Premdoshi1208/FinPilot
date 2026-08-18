import { cn } from "@/lib/cn";
import type { InputHTMLAttributes } from "react";

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label?: string;
};

export function Input({ className, label, id, ...props }: InputProps) {
  return (
    <div className="min-w-0">
      {label ? (
        <label htmlFor={id} className="mb-1.5 block text-[12px] font-medium text-secondary">
          {label}
        </label>
      ) : null}
      <input
        id={id}
        className={cn(
          "h-9 w-full rounded-md border border-border bg-card px-3 text-[13px] text-foreground shadow-xs outline-none transition-colors placeholder:text-muted",
          "hover:border-strong focus-visible:border-accent",
          className,
        )}
        {...props}
      />
    </div>
  );
}
