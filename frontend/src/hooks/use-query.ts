"use client";

import { useCallback, useEffect, useState } from "react";
import { isApiError, toApiError, type ApiError } from "@/lib/api";

export type QueryState<T> = {
  loading: boolean;
  data: T | null;
  error: ApiError | null;
  refetch: () => void;
};

export function useQuery<T>(
  fn: (signal: AbortSignal) => Promise<T>,
  deps: readonly unknown[] = [],
): QueryState<T> {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);

  const refetch = useCallback(() => {
    setLoading(true);
    setError(null);
    setTick((value) => value + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;

    fn(controller.signal)
      .then((result) => {
        if (cancelled) return;
        setData(result);
        setError(null);
        setLoading(false);
      })
      .catch((reason: unknown) => {
        if (cancelled) return;
        const apiError = toApiError(reason);
        if (apiError.code === "cancelled") return;
        setData(null);
        setError(apiError);
        setLoading(false);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- caller supplies fetch identity via deps
  }, [...deps, tick]);

  return { loading, data, error, refetch };
}

export function ignoreCancelled(error: unknown): boolean {
  return isApiError(error) && error.code === "cancelled";
}
