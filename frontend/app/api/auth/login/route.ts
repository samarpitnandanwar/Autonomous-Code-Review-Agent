import { NextResponse } from "next/server";

import {
  REFRESH_COOKIE_NAME,
  backendAuthUrl,
  refreshCookieOptions,
} from "@/lib/api/auth-cookies";
import { getErrorMessage } from "@/lib/api/config";
import type { ApiErrorBody, AuthResponse } from "@/types/auth";

const REFRESH_MAX_AGE = 60 * 60 * 24 * 7;

export async function POST(request: Request) {
  const body = await request.json();
  const upstream = await fetch(backendAuthUrl("/login"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "User-Agent": request.headers.get("user-agent") ?? "codeguardian-frontend",
    },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  const payload = (await upstream.json()) as AuthResponse | ApiErrorBody;
  if (!upstream.ok) {
    return NextResponse.json(
      {
        detail: getErrorMessage(payload as ApiErrorBody, "Email or password is incorrect."),
        code: (payload as ApiErrorBody).code,
      },
      { status: upstream.status },
    );
  }

  const refreshToken = upstream.headers.get("X-Refresh-Token");
  const response = NextResponse.json(payload);
  if (refreshToken) {
    response.cookies.set(
      REFRESH_COOKIE_NAME,
      refreshToken,
      refreshCookieOptions(REFRESH_MAX_AGE),
    );
  }
  return response;
}
