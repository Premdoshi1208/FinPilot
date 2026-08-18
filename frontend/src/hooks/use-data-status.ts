"use client";

import { endpoints } from "@/lib/api";
import { useQuery } from "@/hooks/use-query";

export function useDataStatus() {
  return useQuery((signal) => endpoints.dataStatus({ signal }), []);
}

export function useHealth() {
  return useQuery((signal) => endpoints.health({ signal }), []);
}
