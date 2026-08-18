import type { Metadata } from "next";
import { AgentsView } from "@/components/agents/agents-view";

export const metadata: Metadata = {
  title: "Agent Center",
  description:
    "Observe how FinPilot's specialized agents collaborate to analyze financial activity.",
};

export default function AgentsPage() {
  return <AgentsView />;
}
