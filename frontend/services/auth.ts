"use client";

import { AUTH_BFF_BASE, ApiError, getErrorMessage } from "@/lib/api/config";
import type {
  ApiErrorBody,
  AuthResponse,
  AuthUser,
  LoginInput,
  RegisterInput,
} from "@/types/auth";
import { useAuthStore } from "@/store/auth-store";

async function parseJson<T>(response: Response): Promise<T | ApiErrorBody> {
  try {
    return (await response.json()) as T | ApiErrorBody;
  } catch {
    return { detail: "Something went wrong. Please try again." };
  }
}

async function authFetch<T>(
  path: string,
  init: RequestInit = {},
  accessToken?: string | null,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(`${AUTH_BFF_BASE}${path}`, {
    ...init,
    headers,
    credentials: "same-origin",
    cache: "no-store",
  });

  const payload = await parseJson<T>(response);
  if (!response.ok) {
    throw new ApiError(
      getErrorMessage(payload as ApiErrorBody, "Something went wrong. Please try again."),
      response.status,
      (payload as ApiErrorBody).code,
    );
  }
  return payload as T;
}

let refreshPromise: Promise<AuthResponse> | null = null;

async function refreshSession(): Promise<AuthResponse> {
  if (!refreshPromise) {
    refreshPromise = authFetch<AuthResponse>("/refresh", { method: "POST" }).finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

export const authService = {
  async register(input: RegisterInput): Promise<AuthUser> {
    return authFetch<AuthUser>("/register", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },

  async login(input: LoginInput): Promise<AuthResponse> {
    const session = await authFetch<AuthResponse>("/login", {
      method: "POST",
      body: JSON.stringify(input),
    });
    useAuthStore.getState().setSession(session.user, session.access_token);
    return session;
  },

  async refresh(): Promise<AuthResponse> {
    const session = await refreshSession();
    useAuthStore.getState().setSession(session.user, session.access_token);
    return session;
  },

  async me(accessToken: string): Promise<AuthUser> {
    return authFetch<AuthUser>("/me", { method: "GET" }, accessToken);
  },

  async logout(): Promise<void> {
    try {
      await authFetch<{ message: string }>("/logout", { method: "POST" });
    } finally {
      useAuthStore.getState().clearSession();
    }
  },

  async logoutAll(accessToken: string): Promise<void> {
    try {
      await authFetch<{ message: string }>(
        "/logout-all",
        { method: "POST" },
        accessToken,
      );
    } finally {
      useAuthStore.getState().clearSession();
    }
  },

  async bootstrap(): Promise<void> {
    const store = useAuthStore.getState();
    store.setLoading(true);
    try {
      const session = await refreshSession();
      store.setSession(session.user, session.access_token);
    } catch {
      store.clearSession();
    }
  },
};

/**
 * Authenticated API helper for future backend calls.
 * Attaches the in-memory access token and refreshes once on 401.
 */
export async function apiClient<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const backendBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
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

  const payload = await parseJson<T>(response);
  if (!response.ok) {
    throw new ApiError(
      getErrorMessage(payload as ApiErrorBody, "Something went wrong. Please try again."),
      response.status,
      (payload as ApiErrorBody).code,
    );
  }
  return payload as T;
}
