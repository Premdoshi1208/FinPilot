import type { Metadata } from "next";
import { TransactionsView } from "@/components/transactions/transactions-view";

export const metadata: Metadata = {
  title: "Transactions",
  description: "Search, filter, and inspect financial activity across connected accounts.",
};

export default function TransactionsPage() {
  return <TransactionsView />;
}
