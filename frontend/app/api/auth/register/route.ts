import { NextResponse } from "next/server";

import { backendAuthUrl } from "@/lib/api/auth-cookies";
import { getErrorMessage } from "@/lib/api/config";
import type { ApiErrorBody } from "@/types/auth";

export async function POST(request: Request) {
  const body = await request.json();
  const upstream = await fetch(backendAuthUrl("/register"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  const payload = (await upstream.json()) as ApiErrorBody | Record<string, unknown>;
  if (!upstream.ok) {
    return NextResponse.json(
      {
        detail: getErrorMessage(
          payload as ApiErrorBody,
          "Unable to create account. Please try again.",
        ),
        code: (payload as ApiErrorBody).code,
      },
      { status: upstream.status },
    );
  }

  return NextResponse.json(payload, { status: 201 });
}
