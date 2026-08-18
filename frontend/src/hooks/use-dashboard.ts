"use client";

import { endpoints } from "@/lib/api";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { useQuery } from "@/hooks/use-query";

export function useDashboard() {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery((signal) => endpoints.dashboard({ signal }), [datasetEpoch]);
}
