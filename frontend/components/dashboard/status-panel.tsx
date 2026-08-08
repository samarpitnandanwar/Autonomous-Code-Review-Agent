import type { PlatformHealth, ServiceStatus } from "@/types/health";

function statusColor(status: ServiceStatus): string {
  switch (status) {
    case "ok":
      return "text-success";
    case "degraded":
      return "text-warning";
    default:
      return "text-danger";
  }
}

function statusDot(status: ServiceStatus): string {
  switch (status) {
    case "ok":
      return "bg-success";
    case "degraded":
      return "bg-warning";
    default:
      return "bg-danger";
  }
}

interface StatusPanelProps {
  health: PlatformHealth;
}

export function StatusPanel({ health }: StatusPanelProps) {
  const services = [
    {
      label: "Frontend",
      status: health.frontend.status,
      detail: `v${health.frontend.version}`,
    },
    {
      label: "Backend",
      status: (health.backend?.status ?? "unavailable") as ServiceStatus,
      detail: health.backend
        ? `v${health.backend.version} · ${health.backend.environment}`
        : "Unreachable",
      dependencies: health.backend?.dependencies ?? [],
    },
    {
      label: "AI Service",
      status: (health.aiService?.status ?? "unavailable") as ServiceStatus,
      detail: health.aiService
        ? `v${health.aiService.version} · ${health.aiService.environment}`
        : "Unreachable",
      dependencies: health.aiService?.dependencies ?? [],
    },
  ];

  return (
    <section className="space-y-4" aria-label="Platform health">
      <div className="flex items-end justify-between gap-4">
        <div>
          <h2 className="text-lg font-medium text-text">Service status</h2>
          <p className="text-sm text-muted">
            Live health probes across the monorepo stack
          </p>
        </div>
        {health.errors.length > 0 ? (
          <p className="text-sm text-warning" role="status">
            {health.errors.join(" · ")}
          </p>
        ) : null}
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {services.map((service) => (
          <article
            key={service.label}
            className="rounded-lg border border-border bg-card/80 p-5"
          >
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-medium text-text">{service.label}</h3>
              <span className="inline-flex items-center gap-2 text-xs uppercase tracking-wide">
                <span
                  className={`h-2 w-2 rounded-full ${statusDot(service.status)}`}
                  aria-hidden
                />
                <span className={statusColor(service.status)}>
                  {service.status}
                </span>
              </span>
            </div>
            <p className="mb-4 text-sm text-muted">{service.detail}</p>
            {"dependencies" in service &&
            Array.isArray(service.dependencies) &&
            service.dependencies.length > 0 ? (
              <ul className="space-y-2 border-t border-border pt-3">
                {service.dependencies.map((dep) => (
                  <li
                    key={dep.name}
                    className="flex items-start justify-between gap-3 text-xs"
                  >
                    <span className="text-muted">{dep.name}</span>
                    <span className={`text-right ${statusColor(dep.status)}`}>
                      {dep.status}
                      {dep.detail ? (
                        <span className="mt-0.5 block text-muted">
                          {dep.detail}
                        </span>
                      ) : null}
                    </span>
                  </li>
                ))}
              </ul>
            ) : null}
          </article>
        ))}
      </div>
    </section>
  );
}
