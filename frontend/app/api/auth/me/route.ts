import { NextResponse } from "next/server";

import { backendAuthUrl } from "@/lib/api/auth-cookies";
import { getErrorMessage } from "@/lib/api/config";
import type { ApiErrorBody, AuthUser } from "@/types/auth";

export async function GET(request: Request) {
  const authHeader = request.headers.get("authorization");
  if (!authHeader) {
    return NextResponse.json(
      { detail: "Not authenticated.", code: "unauthorized" },
      { status: 401 },
    );
  }

  const upstream = await fetch(backendAuthUrl("/me"), {
    headers: { Authorization: authHeader },
    cache: "no-store",
  });

  const payload = (await upstream.json()) as AuthUser | ApiErrorBody;
  if (!upstream.ok) {
    return NextResponse.json(
      {
        detail: getErrorMessage(payload as ApiErrorBody, "Not authenticated."),
        code: (payload as ApiErrorBody).code,
      },
      { status: upstream.status },
    );
  }

  return NextResponse.json(payload);
}
