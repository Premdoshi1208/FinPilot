"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ArrowLeftRight,
  ChartColumn,
  Database,
  LayoutDashboard,
  MessageSquareText,
  ScanSearch,
  Workflow,
  type LucideIcon,
} from "lucide-react";
import { LogoMark } from "@/components/layout/logo";
import { StatusDot } from "@/components/ui/status-dot";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { cn } from "@/lib/cn";
import {
  NAV_PRIMARY,
  NAV_SECONDARY,
  PRODUCT_NAME,
  PRODUCT_TAGLINE,
  type NavIconId,
} from "@/lib/constants";

const ICONS: Record<NavIconId, LucideIcon> = {
  overview: LayoutDashboard,
  transactions: ArrowLeftRight,
  analytics: ChartColumn,
  insights: ScanSearch,
  agents: Workflow,
  ask: MessageSquareText,
  data: Database,
};

function NavLink({
  href,
  label,
  icon,
  onNavigate,
}: {
  href: string;
  label: string;
  icon: NavIconId;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();
  const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
  const Icon = ICONS[icon];

  return (
    <Link
      href={href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex items-center gap-2.5 rounded-md border-l-2 px-3 py-2 text-[13px] font-medium transition-colors",
        active
          ? "border-l-accent bg-card text-foreground shadow-xs"
          : "border-l-transparent text-muted hover:bg-card-hover hover:text-foreground",
      )}
    >
      <Icon className="size-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
      <span className="whitespace-nowrap">{label}</span>
    </Link>
  );
}

export function Sidebar({
  onNavigate,
  className,
}: {
  onNavigate?: () => void;
  className?: string;
}) {
  const { data, error } = useDataStatusContext();
  const connected = Boolean(data?.connected) && !error;

  return (
    <aside
      className={cn(
        "flex h-full w-[240px] shrink-0 flex-col border-r border-border bg-sidebar",
        className,
      )}
      aria-label="FinPilot"
    >
      <div className="flex items-center gap-3 px-5 py-5">
        <LogoMark />
        <div className="min-w-0">
          <p className="text-[15px] font-semibold leading-none tracking-tight">
            {PRODUCT_NAME}
          </p>
          <p className="mt-1.5 truncate text-[11px] leading-none text-muted">
            {PRODUCT_TAGLINE}
          </p>
        </div>
      </div>

      <nav aria-label="Primary" className="flex-1 px-3">
        <ul className="flex flex-col gap-0.5">
          {NAV_PRIMARY.map((item) => (
            <li key={item.href}>
              <NavLink {...item} onNavigate={onNavigate} />
            </li>
          ))}
        </ul>

        <p className="mt-6 px-3 text-[10px] font-medium uppercase tracking-[0.14em] text-muted">
          Data
        </p>
        <ul className="mt-2 flex flex-col gap-0.5">
          {NAV_SECONDARY.map((item) => (
            <li key={item.href}>
              <NavLink {...item} onNavigate={onNavigate} />
            </li>
          ))}
        </ul>
      </nav>

      <div className="mt-auto border-t border-border px-5 py-4">
        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-muted">
          Data status
        </p>
        <div className="mt-2.5 flex items-start gap-2.5">
          <StatusDot tone={connected ? "positive" : "neutral"} className="mt-1.5" />
          <p className="text-[13px] leading-snug text-secondary">
            {connected
              ? data?.message ?? "Financial data connected"
              : "No financial data connected"}
          </p>
        </div>
      </div>
    </aside>
  );
}
