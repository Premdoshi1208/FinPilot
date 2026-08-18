import type { Metadata } from "next";
import { DataView } from "@/components/data/data-view";

export const metadata: Metadata = {
  title: "Financial Data",
  description: "Import and manage the data FinPilot uses for financial analysis.",
};

export default function DataPage() {
  return <DataView />;
}
