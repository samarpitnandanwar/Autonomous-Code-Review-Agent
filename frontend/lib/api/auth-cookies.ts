import { cookies } from "next/headers";

import { getBackendBaseUrl } from "@/lib/api/config";

export const REFRESH_COOKIE_NAME = "cg_refresh";

export function backendAuthUrl(path: string): string {
  return `${getBackendBaseUrl()}/api/v1/auth${path}`;
}

export async function readRefreshCookie(): Promise<string | undefined> {
  const jar = await cookies();
  return jar.get(REFRESH_COOKIE_NAME)?.value;
}

export function refreshCookieOptions(maxAgeSeconds: number) {
  const secure = process.env.NODE_ENV === "production";
  return {
    httpOnly: true,
    secure,
    sameSite: "lax" as const,
    path: "/",
    maxAge: maxAgeSeconds,
  };
}
