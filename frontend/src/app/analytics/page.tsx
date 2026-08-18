import type { Metadata } from "next";
import { AnalyticsView } from "@/components/analytics/analytics-view";

export const metadata: Metadata = {
  title: "Analytics",
  description: "Understand how money moves across your financial life.",
};

export default function AnalyticsPage() {
  return <AnalyticsView />;
}
