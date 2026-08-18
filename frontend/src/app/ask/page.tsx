import type { Metadata } from "next";
import { AskView } from "@/components/chat/ask-view";

export const metadata: Metadata = {
  title: "Ask FinPilot",
  description: "Ask questions grounded in your financial activity.",
};

export default function AskPage() {
  return <AskView />;
}
