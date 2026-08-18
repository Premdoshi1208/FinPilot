import { TRANSACTION_COLUMNS } from "@/lib/constants";
import { TransactionRow } from "@/components/transactions/transaction-row";
import type { Transaction } from "@/lib/api";

export function TransactionTable({
  transactions,
}: {
  transactions: Transaction[];
}) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-[720px] w-full border-collapse text-left">
        <thead className="border-b border-border bg-elevated">
          <tr>
            {TRANSACTION_COLUMNS.map((column) => (
              <th
                key={column}
                className="px-5 py-3 text-[11px] font-medium uppercase tracking-[0.08em] text-muted"
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {transactions.map((transaction) => (
            <TransactionRow key={transaction.id} transaction={transaction} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
