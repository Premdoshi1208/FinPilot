import type { Metadata } from "next";
import { OverviewView } from "@/components/dashboard/overview-view";

export const metadata: Metadata = {
  title: "Overview",
  description:
    "Financial intelligence across your accounts, cash flow, spending, risk, and AI recommendations.",
};

export default function OverviewPage() {
  return <OverviewView />;
}
