"use client";

import { useState, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { Menu } from "lucide-react";
import { LogoMark } from "@/components/layout/logo";
import { MobileNav } from "@/components/layout/mobile-nav";
import { Sidebar } from "@/components/layout/sidebar";
import { ApiUnavailableBanner } from "@/components/ui/api-unavailable-banner";
import { Button } from "@/components/ui/button";
import { DataStatusProvider } from "@/components/providers/data-status-provider";
import { cn } from "@/lib/cn";
import { PRODUCT_NAME } from "@/lib/constants";

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const isAsk = pathname === "/ask";

  return (
    <DataStatusProvider>
      <div className="flex min-h-dvh flex-1 bg-app">
        <div className="sticky top-0 hidden h-dvh lg:flex">
          <Sidebar />
        </div>

        <MobileNav open={open} onClose={() => setOpen(false)} />

        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
          <div className="flex items-center gap-3 border-b border-border bg-sidebar px-3 py-2.5 lg:hidden">
            <Button
              variant="ghost"
              size="sm"
              aria-label="Open navigation"
              onClick={() => setOpen(true)}
            >
              <Menu className="size-4" strokeWidth={1.75} />
            </Button>
            <LogoMark className="size-7" />
            <span className="text-[14px] font-semibold tracking-tight">
              {PRODUCT_NAME}
            </span>
          </div>

          <ApiUnavailableBanner />

          <main
            className={cn(
              "flex min-h-0 min-w-0 flex-1 flex-col",
              isAsk ? "overflow-hidden" : "overflow-y-auto",
            )}
          >
            {isAsk ? (
              children
            ) : (
              <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-6 px-4 py-5 sm:px-6 lg:gap-7 lg:px-8 lg:py-7">
                {children}
              </div>
            )}
          </main>
        </div>
      </div>
    </DataStatusProvider>
  );
}
