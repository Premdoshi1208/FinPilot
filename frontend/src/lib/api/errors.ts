export type ApiErrorCode =
  | "network"
  | "timeout"
  | "http"
  | "parse"
  | "cancelled"
  | "ai_unavailable";

type ApiErrorInit = {
  status?: number | null;
  code: ApiErrorCode;
  details?: unknown;
};

export class ApiError extends Error {
  readonly status: number | null;
  readonly code: ApiErrorCode;
  readonly details?: unknown;

  constructor(message: string, init: ApiErrorInit) {
    super(message);
    this.name = "ApiError";
    this.status = init.status ?? null;
    this.code = init.code;
    this.details = init.details;
  }

  get isUnreachable(): boolean {
    return this.code === "network" || this.code === "timeout";
  }

  get isUnavailable(): boolean {
    return this.isUnreachable || this.isAiUnavailable;
  }

  get isAiUnavailable(): boolean {
    return this.code === "ai_unavailable" || this._detailCode() === "ai_unavailable";
  }

  private _detailCode(): string | null {
    if (!this.details || typeof this.details !== "object" || !("detail" in this.details)) {
      return null;
    }
    const detail = (this.details as { detail: unknown }).detail;
    if (detail && typeof detail === "object" && "code" in detail) {
      const code = (detail as { code: unknown }).code;
      return typeof code === "string" ? code : null;
    }
    return null;
  }
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

export function toApiError(value: unknown): ApiError {
  if (value instanceof ApiError) return value;
  if (value instanceof TypeError) {
    return new ApiError(
      "Unable to reach the FinPilot API. The financial intelligence service is currently unavailable.",
      { code: "network" },
    );
  }
  if (value instanceof Error) {
    return new ApiError(value.message, { code: "http" });
  }
  return new ApiError("Unable to reach the FinPilot API.", { code: "network" });
}

export function apiErrorCopy(error: ApiError): { title: string; description: string } {
  if (error.isUnreachable) {
    return {
      title: "Unable to reach FinPilot API",
      description: "The financial intelligence service is currently unavailable.",
    };
  }
  if (error.isAiUnavailable) {
    return {
      title: "AI unavailable",
      description: error.message,
    };
  }
  return {
    title: "FinPilot API error",
    description: error.message,
  };
}
