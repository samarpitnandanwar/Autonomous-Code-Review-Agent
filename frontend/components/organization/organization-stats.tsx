import { FolderGit2, Gauge, ShieldAlert, ShieldCheck, Users, UsersRound } from "lucide-react";

import { MetricCard } from "@/components/dashboard/metric-card";
import { formatOrganizationScore } from "@/lib/organization-ui";
import type { OrganizationStats } from "@/types/organization";

export interface OrganizationStatsProps {
  stats: OrganizationStats | null;
  loading?: boolean;
}

export function OrganizationStatsPanel({
  stats,
  loading = false,
}: OrganizationStatsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <MetricCard
        title="Members"
        value={stats ? String(stats.members) : "—"}
        icon={Users}
        loading={loading}
      />
      <MetricCard
        title="Teams"
        value={stats ? String(stats.teams) : "—"}
        icon={UsersRound}
        loading={loading}
      />
      <MetricCard
        title="Projects"
        value={stats ? String(stats.projects) : "—"}
        icon={FolderGit2}
        loading={loading}
      />
      <MetricCard
        title="Reviews"
        value={stats ? String(stats.reviews) : "—"}
        icon={ShieldCheck}
        loading={loading}
      />
      <MetricCard
        title="Quality score"
        value={formatOrganizationScore(stats?.quality_score ?? null)}
        icon={Gauge}
        loading={loading}
      />
      <MetricCard
        title="Security score"
        value={formatOrganizationScore(stats?.security_score ?? null)}
        icon={ShieldCheck}
        loading={loading}
      />
      <MetricCard
        title="Critical findings"
        value={stats ? String(stats.critical_findings) : "—"}
        icon={ShieldAlert}
        status={
          stats && stats.critical_findings > 0 ? "danger" : "default"
        }
        loading={loading}
      />
    </div>
  );
}
