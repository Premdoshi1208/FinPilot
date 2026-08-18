"use client";

import { endpoints } from "@/lib/api";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { useQuery } from "@/hooks/use-query";

export function useAgents() {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery((signal) => endpoints.agents({ signal }), [datasetEpoch]);
}

export function useAgentRuns() {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery((signal) => endpoints.agentRuns({ signal }), [datasetEpoch]);
}

export function useAgentEvents() {
  const { datasetEpoch } = useDataStatusContext();
  return useQuery((signal) => endpoints.agentEvents(undefined, { signal }), [datasetEpoch]);
}
