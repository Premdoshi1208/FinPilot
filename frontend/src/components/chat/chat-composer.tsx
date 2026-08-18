"use client";

import { ArrowUp } from "lucide-react";
import { Button } from "@/components/ui/button";

export function ChatComposer({
  value,
  onChange,
  onSubmit,
  disabled,
}: {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
}) {
  return (
    <form
      className="border-t border-border p-3"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <div className="flex items-end gap-2 rounded-md border border-border bg-elevated px-3 py-2 focus-within:border-accent">
        <label htmlFor="ask-finpilot" className="sr-only">
          Ask FinPilot about your finances
        </label>
        <textarea
          id="ask-finpilot"
          rows={2}
          value={value}
          disabled={disabled}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              onSubmit();
            }
          }}
          placeholder="Ask FinPilot about your finances..."
          className="max-h-32 min-h-[44px] w-full resize-none bg-transparent text-[13px] text-foreground outline-none placeholder:text-muted"
        />
        <Button
          type="submit"
          variant="primary"
          size="sm"
          disabled={disabled || value.trim().length === 0}
          aria-label="Send"
        >
          <ArrowUp className="size-4" strokeWidth={1.75} />
        </Button>
      </div>
    </form>
  );
}
