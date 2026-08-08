import { NextResponse } from "next/server";

import {
  REFRESH_COOKIE_NAME,
  backendAuthUrl,
  readRefreshCookie,
  refreshCookieOptions,
} from "@/lib/api/auth-cookies";
import { getErrorMessage } from "@/lib/api/config";
import type { ApiErrorBody, AuthResponse } from "@/types/auth";

const REFRESH_MAX_AGE = 60 * 60 * 24 * 7;

export async function POST(request: Request) {
  const refreshToken = await readRefreshCookie();
  if (!refreshToken) {
    return NextResponse.json(
      { detail: "Session expired. Please sign in again.", code: "unauthorized" },
      { status: 401 },
    );
  }

  const upstream = await fetch(backendAuthUrl("/refresh"), {
    method: "POST",
    headers: {
      "X-Refresh-Token": refreshToken,
      "User-Agent": request.headers.get("user-agent") ?? "codeguardian-frontend",
    },
    cache: "no-store",
  });

  const payload = (await upstream.json()) as AuthResponse | ApiErrorBody;
  if (!upstream.ok) {
    const response = NextResponse.json(
      {
        detail: getErrorMessage(
          payload as ApiErrorBody,
          "Session expired. Please sign in again.",
        ),
        code: (payload as ApiErrorBody).code,
      },
      { status: upstream.status },
    );
    response.cookies.set(REFRESH_COOKIE_NAME, "", refreshCookieOptions(0));
    return response;
  }

  const nextRefresh = upstream.headers.get("X-Refresh-Token");
  const response = NextResponse.json(payload);
  if (nextRefresh) {
    response.cookies.set(
      REFRESH_COOKIE_NAME,
      nextRefresh,
      refreshCookieOptions(REFRESH_MAX_AGE),
    );
  }
  return response;
}
