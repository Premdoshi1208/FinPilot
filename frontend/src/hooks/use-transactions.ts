"use client";

import { endpoints } from "@/lib/api";
import type { TransactionQuery } from "@/lib/api";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { useQuery } from "@/hooks/use-query";

export function useTransactions(query: TransactionQuery = {}) {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery(
    (signal) => endpoints.transactions(query, { signal }),
    [
      datasetEpoch,
      query.search,
      query.category,
      query.accountId,
      query.from,
      query.to,
      query.status,
      query.page,
      query.pageSize,
    ],
  );
}
