"use client";

import { endpoints } from "@/lib/api";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { useQuery } from "@/hooks/use-query";

export function useAnalytics() {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery((signal) => endpoints.analytics({ signal }), [datasetEpoch]);
}
