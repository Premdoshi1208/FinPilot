"use client";

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import type { ApiError, DataStatus } from "@/lib/api";
import { useDataStatus } from "@/hooks/use-data-status";

type DataStatusContextValue = {
  loading: boolean;
  data: DataStatus | null;
  error: ApiError | null;
  refetch: () => void;
  apiUnavailable: boolean;
  datasetEpoch: number;
  notifyDatasetChanged: () => void;
};

const DataStatusContext = createContext<DataStatusContextValue | null>(null);

export function DataStatusProvider({ children }: { children: ReactNode }) {
  const query = useDataStatus();
  const [datasetEpoch, setDatasetEpoch] = useState(0);
  const refetchStatus = query.refetch;
  const notifyDatasetChanged = useCallback(() => {
    setDatasetEpoch((value) => value + 1);
    refetchStatus();
  }, [refetchStatus]);
  const value = useMemo<DataStatusContextValue>(
    () => ({
      ...query,
      apiUnavailable: Boolean(query.error?.isUnreachable),
      datasetEpoch,
      notifyDatasetChanged,
    }),
    [query, datasetEpoch, notifyDatasetChanged],
  );

  return (
    <DataStatusContext.Provider value={value}>
      {children}
    </DataStatusContext.Provider>
  );
}

export function useDataStatusContext(): DataStatusContextValue {
  const context = useContext(DataStatusContext);
  if (!context) {
    throw new Error("useDataStatusContext must be used within DataStatusProvider");
  }
  return context;
}
