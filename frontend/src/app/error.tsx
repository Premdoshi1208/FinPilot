"use client";

import { ErrorState } from "@/components/ui/error-state";

export default function AppError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex flex-1 items-center justify-center py-16">
      <ErrorState
        title="Something went wrong"
        description="The FinPilot interface encountered an unexpected error. You can try again without leaving the application."
        onRetry={reset}
      />
      {error.digest ? <span className="sr-only">Reference {error.digest}</span> : null}
    </div>
  );
}
