import { Amount } from "@/components/ui/amount";
import { Badge } from "@/components/ui/badge";
import { formatDate } from "@/lib/format";
import type { Transaction } from "@/lib/api";

export function TransactionRow({ transaction }: { transaction: Transaction }) {
  return (
    <tr className="border-b border-border last:border-b-0 hover:bg-card-hover">
      <td className="whitespace-nowrap px-5 py-3 text-[13px] text-secondary">
        {formatDate(transaction.date)}
      </td>
      <td className="max-w-[16rem] px-5 py-3 text-[13px] font-medium break-words text-foreground">
        {transaction.merchant}
      </td>
      <td className="px-5 py-3 text-[13px] text-secondary">
        {transaction.accountName ?? "—"}
      </td>
      <td className="px-5 py-3 text-[13px] text-secondary">
        {transaction.category ?? "—"}
      </td>
      <td className="px-5 py-3 text-right text-[13px]">
        <Amount value={transaction.amount} currency={transaction.currency} />
      </td>
      <td className="px-5 py-3">
        <Badge>{transaction.status}</Badge>
      </td>
    </tr>
  );
}
