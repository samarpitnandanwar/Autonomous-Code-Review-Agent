import type { ApiErrorBody } from "@/types/auth";

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function getErrorMessage(payload: ApiErrorBody | null, fallback: string): string {
  if (!payload?.detail) return fallback;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail) && payload.detail[0]?.msg) {
    return payload.detail[0].msg;
  }
  return fallback;
}

/** Browser-facing auth BFF base (same origin, httpOnly cookie safe). */
export const AUTH_BFF_BASE = "/api/auth";

/** Direct FastAPI URL for non-auth platform calls. */
export function getBackendBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
}
