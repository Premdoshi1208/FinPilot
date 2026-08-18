import { cn } from "@/lib/cn";

export function LogoMark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "flex size-8 shrink-0 items-center justify-center rounded-md border border-strong bg-elevated shadow-xs",
        className,
      )}
      aria-hidden="true"
    >
      <svg
        width={16}
        height={16}
        viewBox="0 0 16 16"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        focusable="false"
      >
        <circle
          cx="8"
          cy="8"
          r="5.25"
          stroke="currentColor"
          strokeWidth="1.4"
          className="text-secondary"
        />
        <path
          d="M8 3.25L8.9 8L8 12.75L7.1 8L8 3.25Z"
          fill="currentColor"
          className="text-accent"
        />
      </svg>
    </span>
  );
}
