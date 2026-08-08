export type ServiceStatus = "ok" | "degraded" | "unavailable";

export interface DependencyHealth {
  name: string;
  status: ServiceStatus;
  detail?: string | null;
  latency_ms?: number | null;
}

export interface HealthResponse {
  status: ServiceStatus;
  service: string;
  version: string;
  environment: string;
  dependencies: DependencyHealth[];
}

export interface PlatformHealth {
  frontend: {
    status: ServiceStatus;
    service: string;
    version: string;
  };
  backend: HealthResponse | null;
  aiService: HealthResponse | null;
  errors: string[];
}
