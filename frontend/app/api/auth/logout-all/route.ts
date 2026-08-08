import { NextResponse } from "next/server";

import {
  REFRESH_COOKIE_NAME,
  backendAuthUrl,
  refreshCookieOptions,
} from "@/lib/api/auth-cookies";
import { getErrorMessage } from "@/lib/api/config";
import type { ApiErrorBody } from "@/types/auth";

export async function POST(request: Request) {
  const authHeader = request.headers.get("authorization");
  if (!authHeader) {
    return NextResponse.json(
      { detail: "Not authenticated.", code: "unauthorized" },
      { status: 401 },
    );
  }

  const upstream = await fetch(backendAuthUrl("/logout-all"), {
    method: "POST",
    headers: { Authorization: authHeader },
    cache: "no-store",
  });

  const payload = (await upstream.json()) as ApiErrorBody | { message: string };
  if (!upstream.ok) {
    return NextResponse.json(
      {
        detail: getErrorMessage(payload as ApiErrorBody, "Unable to sign out."),
        code: (payload as ApiErrorBody).code,
      },
      { status: upstream.status },
    );
  }

  const response = NextResponse.json(payload);
  response.cookies.set(REFRESH_COOKIE_NAME, "", refreshCookieOptions(0));
  return response;
}
