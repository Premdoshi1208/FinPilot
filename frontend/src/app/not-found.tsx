import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center py-20 text-center">
      <p className="text-[11px] font-medium uppercase tracking-[0.16em] text-muted">
        404
      </p>
      <h1 className="mt-2 text-[1.75rem] font-semibold tracking-tight">Page not found</h1>
      <p className="mt-2 max-w-md text-[13px] text-secondary">
        That route is not part of the FinPilot workspace.
      </p>
      <Link
        href="/"
        className="mt-6 inline-flex h-9 items-center rounded-md bg-accent px-3.5 text-[13px] font-medium text-white hover:bg-accent-hover"
      >
        Back to Overview
      </Link>
    </div>
  );
}
