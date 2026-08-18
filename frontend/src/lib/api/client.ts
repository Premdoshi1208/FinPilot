import { ApiError } from "@/lib/api/errors";

const DEFAULT_TIMEOUT_MS = 8000;

export function getApiBaseUrl(): string {
  const fromEnv = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  // Prefer IPv4. On this machine `localhost:8000` resolves to IPv6 first and
  // hits an unrelated Docker listener, while FinPilot listens on 127.0.0.1:8000.
  return fromEnv && fromEnv.length > 0 ? fromEnv.replace(/\/$/, "") : "http://127.0.0.1:8000";
}

type QueryValue = string | number | boolean | null | undefined;

type RequestOptions = {
  params?: Record<string, QueryValue>;
  body?: unknown;
  signal?: AbortSignal;
  timeoutMs?: number;
};

function buildUrl(path: string, params?: Record<string, QueryValue>): string {
  const base = getApiBaseUrl();
  const url = path.startsWith("http") ? new URL(path) : new URL(path, `${base}/`);

  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value === undefined || value === null || value === "" || value === "all") {
        continue;
      }
      url.searchParams.set(key, String(value));
    }
  }

  return url.toString();
}

function combineSignals(timeoutMs: number, userSignal?: AbortSignal): AbortSignal {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  if (!userSignal) return timeoutSignal;
  if (typeof AbortSignal.any === "function") {
    return AbortSignal.any([userSignal, timeoutSignal]);
  }
  return userSignal;
}

async function parseBody(response: Response): Promise<unknown> {
  const contentType = response.headers.get("content-type") ?? "";
  if (response.status === 204) return null;
  const text = await response.text();
  if (!text) return null;
  if (contentType.includes("application/json")) {
    try {
      return JSON.parse(text) as unknown;
    } catch {
      throw new ApiError("The FinPilot API returned invalid JSON.", {
        code: "parse",
        status: response.status,
      });
    }
  }
  return text;
}

function messageFromHttp(status: number, body: unknown): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (detail && typeof detail === "object") {
      const record = detail as { message?: unknown; code?: unknown };
      if (typeof record.message === "string" && record.message.trim()) return record.message;
      if (record.code === "ai_unavailable") {
        return "AI configuration required. Add GROQ_API_KEY to the backend environment and restart the API.";
      }
    }
  }
  if (body && typeof body === "object" && "message" in body) {
    const message = (body as { message: unknown }).message;
    if (typeof message === "string" && message.trim()) return message;
  }
  if (status === 404) return "The requested FinPilot API resource was not found.";
  if (status === 401 || status === 403) return "The FinPilot API rejected this request.";
  if (status >= 500) return "The FinPilot API encountered an internal error.";
  return `The FinPilot API returned HTTP ${status}.`;
}

function statusLooksLikeAiUnavailable(status: number, body: unknown): boolean {
  if (status !== 503) return false;
  if (!body || typeof body !== "object" || !("detail" in body)) return false;
  const detail = (body as { detail: unknown }).detail;
  return Boolean(detail && typeof detail === "object" && (detail as { code?: unknown }).code === "ai_unavailable");
}

async function request<T>(
  method: string,
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const signal = combineSignals(timeoutMs, options.signal);

  try {
    const response = await fetch(buildUrl(path, options.params), {
      method,
      headers: {
        Accept: "application/json",
        ...(options.body !== undefined ? { "Content-Type": "application/json" } : {}),
      },
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal,
      cache: "no-store",
    });

    const body = await parseBody(response);

    if (!response.ok) {
      const code =
        statusLooksLikeAiUnavailable(response.status, body) ? "ai_unavailable" : "http";
      throw new ApiError(messageFromHttp(response.status, body), {
        code,
        status: response.status,
        details: body,
      });
    }

    return body as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (options.signal?.aborted) {
      throw new ApiError("The request was cancelled.", { code: "cancelled" });
    }
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiError("The FinPilot API request timed out.", { code: "timeout" });
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError("The FinPilot API request timed out.", { code: "timeout" });
    }
    throw new ApiError(
      "Unable to reach the FinPilot API. The financial intelligence service is currently unavailable.",
      { code: "network" },
    );
  }
}

type FormRequestOptions = Omit<RequestOptions, "body">;

async function requestForm<T>(path: string, formData: FormData, options: FormRequestOptions = {}): Promise<T> {
  const timeoutMs = options.timeoutMs ?? 30000;
  const signal = combineSignals(timeoutMs, options.signal);

  try {
    const response = await fetch(buildUrl(path, options.params), {
      method: "POST",
      headers: { Accept: "application/json" },
      body: formData,
      signal,
      cache: "no-store",
    });
    const body = await parseBody(response);
    if (!response.ok) {
      const code = statusLooksLikeAiUnavailable(response.status, body) ? "ai_unavailable" : "http";
      throw new ApiError(messageFromHttp(response.status, body), {
        code,
        status: response.status,
        details: body,
      });
    }
    return body as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (options.signal?.aborted) {
      throw new ApiError("The request was cancelled.", { code: "cancelled" });
    }
    if (error instanceof DOMException && (error.name === "TimeoutError" || error.name === "AbortError")) {
      throw new ApiError("The FinPilot API request timed out.", { code: "timeout" });
    }
    throw new ApiError(
      "Unable to reach the FinPilot API. The financial intelligence service is currently unavailable.",
      { code: "network" },
    );
  }
}

export const apiClient = {
  get<T>(path: string, options?: Omit<RequestOptions, "body">) {
    return request<T>("GET", path, options);
  },
  post<T>(path: string, body?: unknown, options?: RequestOptions) {
    return request<T>("POST", path, { ...options, body });
  },
  postForm<T>(path: string, formData: FormData, options?: FormRequestOptions) {
    return requestForm<T>(path, formData, options);
  },
  put<T>(path: string, body?: unknown, options?: RequestOptions) {
    return request<T>("PUT", path, { ...options, body });
  },
  patch<T>(path: string, body?: unknown, options?: RequestOptions) {
    return request<T>("PATCH", path, { ...options, body });
  },
  delete<T>(path: string, options?: Omit<RequestOptions, "body">) {
    return request<T>("DELETE", path, options);
  },
};

export function subscribeSse<T>(
  path: string,
  onMessage: (data: T) => void,
  onError?: (error: ApiError) => void,
): () => void {
  const source = new EventSource(buildUrl(path));

  source.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as T & { type?: string };
      if (data && typeof data === "object" && "type" in data && data.type === "done") {
        source.close();
        return;
      }
      onMessage(data);
    } catch {
      onError?.(
        new ApiError("Received an invalid event from the FinPilot API.", {
          code: "parse",
        }),
      );
    }
  };

  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) return;
    onError?.(
      new ApiError("The FinPilot event stream is unavailable.", {
        code: "network",
      }),
    );
  };

  return () => source.close();
}
