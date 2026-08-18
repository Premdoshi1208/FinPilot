export function StreamingIndicator() {
  return (
    <span className="inline-flex items-center gap-1" aria-label="Streaming">
      <span className="size-1 animate-pulse rounded-full bg-accent" />
      <span className="size-1 animate-pulse rounded-full bg-accent [animation-delay:120ms]" />
      <span className="size-1 animate-pulse rounded-full bg-accent [animation-delay:240ms]" />
    </span>
  );
}
