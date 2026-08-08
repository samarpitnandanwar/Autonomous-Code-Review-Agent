import { NextResponse } from "next/server";

import { getPlatformHealth } from "@/services/health";
import { env } from "@/lib/env";

export const dynamic = "force-dynamic";

export async function GET() {
  const platform = await getPlatformHealth();
  const overall =
    platform.errors.length === 0 &&
    platform.backend?.status !== "unavailable" &&
    platform.aiService?.status !== "unavailable"
      ? platform.backend?.status === "ok" &&
        (platform.aiService?.status === "ok" ||
          platform.aiService?.status === "degraded")
        ? "ok"
        : "degraded"
      : platform.backend || platform.aiService
        ? "degraded"
        : "unavailable";

  return NextResponse.json({
    status: overall,
    service: "frontend",
    version: env.appVersion,
    name: env.appName,
    platform,
  });
}
