import type { Metadata } from "next";
import { InsightsView } from "@/components/insights/insights-view";

export const metadata: Metadata = {
  title: "AI Insights",
  description:
    "Prioritized findings generated from your financial activity and behavioral patterns.",
};

export default function InsightsPage() {
  return <InsightsView />;
}
