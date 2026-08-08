/**
 * Public environment configuration for the Next.js frontend.
 * Service URLs must come from environment variables — never hardcode localhost
 * inside business logic beyond these documented defaults for local development.
 */

export const env = {
  apiUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
  aiServiceUrl:
    process.env.NEXT_PUBLIC_AI_SERVICE_URL ?? "http://localhost:8001",
  appName: "CodeGuardian AI",
  appVersion: "0.1.0",
} as const;
