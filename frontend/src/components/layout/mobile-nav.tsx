"use client";

import { useEffect } from "react";
import { X } from "lucide-react";
import { Sidebar } from "@/components/layout/sidebar";
import { Button } from "@/components/ui/button";

export function MobileNav({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  useEffect(() => {
    if (!open) return;

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };

    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";

    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
      <button
        type="button"
        className="absolute inset-0 bg-[rgba(17,19,24,0.32)]"
        aria-label="Close navigation"
        onClick={onClose}
      />
      <div className="relative h-full w-[min(240px,86vw)] bg-sidebar shadow-lg">
        <div className="absolute right-2 top-2 z-10">
          <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close navigation">
            <X className="size-4" strokeWidth={1.75} />
          </Button>
        </div>
        <Sidebar onNavigate={onClose} className="h-full border-r-0" />
      </div>
    </div>
  );
}
