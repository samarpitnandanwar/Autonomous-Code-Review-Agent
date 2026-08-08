import { ApiError, getErrorMessage, getBackendBaseUrl } from "@/lib/api/config";
import type { ApiErrorBody } from "@/types/auth";
import { useAuthStore } from "@/store/auth-store";
import { authService } from "@/services/auth";

async function parseJson<T>(response: Response): Promise<T | ApiErrorBody> {
  try {
    return (await response.json()) as T | ApiErrorBody;
  } catch {
    return { detail: "Something went wrong. Please try again." };
  }
}

/**
 * Authenticated API client for FastAPI.
 * Uses in-memory access token and refreshes once on 401 via the auth BFF.
 */
export async function apiClient<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const backendBase = getBackendBaseUrl();
  const run = async (token: string | null) => {
    const headers = new Headers(init.headers);
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (init.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    return fetch(`${backendBase}${path}`, {
      ...init,
      headers,
      credentials: "omit",
      cache: "no-store",
    });
  };

  let token = useAuthStore.getState().accessToken;
  let response = await run(token);

  if (response.status === 401) {
    try {
      const refreshed = await authService.refresh();
      token = refreshed.access_token;
      response = await run(token);
    } catch {
      useAuthStore.getState().clearSession();
      throw new ApiError("Session expired. Please sign in again.", 401);
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const payload = await parseJson<T>(response);
  if (!response.ok) {
    throw new ApiError(
      getErrorMessage(
        payload as ApiErrorBody,
        "Something went wrong. Please try again.",
      ),
      response.status,
      (payload as ApiErrorBody).code,
    );
  }
  return payload as T;
}
