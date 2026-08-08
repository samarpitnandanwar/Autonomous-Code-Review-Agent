import { env } from "@/lib/env";
import type { HealthResponse, PlatformHealth } from "@/types/health";

async function fetchHealth(url: string): Promise<HealthResponse> {
  const response = await fetch(url, {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
  });

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }

  return response.json() as Promise<HealthResponse>;
}

export async function getPlatformHealth(): Promise<PlatformHealth> {
  const errors: string[] = [];
  let backend: HealthResponse | null = null;
  let aiService: HealthResponse | null = null;

  try {
    backend = await fetchHealth(`${env.apiUrl}/health`);
  } catch {
    errors.push("Backend unreachable");
  }

  try {
    aiService = await fetchHealth(`${env.aiServiceUrl}/health`);
  } catch {
    errors.push("AI service unreachable");
  }

  return {
    frontend: {
      status: "ok",
      service: "frontend",
      version: env.appVersion,
    },
    backend,
    aiService,
    errors,
  };
}
