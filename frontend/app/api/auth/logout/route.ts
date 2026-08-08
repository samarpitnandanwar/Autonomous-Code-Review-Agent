import { NextResponse } from "next/server";

import {
  REFRESH_COOKIE_NAME,
  backendAuthUrl,
  readRefreshCookie,
  refreshCookieOptions,
} from "@/lib/api/auth-cookies";

export async function POST() {
  const refreshToken = await readRefreshCookie();
  await fetch(backendAuthUrl("/logout"), {
    method: "POST",
    headers: refreshToken ? { "X-Refresh-Token": refreshToken } : undefined,
    cache: "no-store",
  });

  const response = NextResponse.json({ message: "Signed out successfully." });
  response.cookies.set(REFRESH_COOKIE_NAME, "", refreshCookieOptions(0));
  return response;
}
