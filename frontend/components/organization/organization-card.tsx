import Link from "next/link";
import { Building2, Users } from "lucide-react";

import { RoleBadge } from "@/components/organization/role-badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { Organization } from "@/types/organization";

export interface OrganizationCardProps {
  organization: Organization;
  memberCount?: number;
}

export function OrganizationCard({
  organization,
  memberCount,
}: OrganizationCardProps) {
  return (
    <Card className="transition-colors hover:border-primary/40">
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div className="flex items-start gap-3">
          <div className="flex size-9 items-center justify-center rounded-md border border-border bg-surface text-primary">
            <Building2 className="size-4" aria-hidden />
          </div>
          <div>
            <CardTitle className="text-base">
              <Link href="/organization" className="hover:text-primary">
                {organization.name}
              </Link>
            </CardTitle>
            <p className="mt-0.5 text-xs text-muted">{organization.slug}</p>
          </div>
        </div>
        {organization.role ? <RoleBadge role={organization.role} /> : null}
      </CardHeader>
      <CardContent className="space-y-2">
        {organization.description ? (
          <p className="text-sm text-muted line-clamp-2">
            {organization.description}
          </p>
        ) : (
          <p className="text-sm text-muted">No description.</p>
        )}
        {memberCount != null ? (
          <p className="inline-flex items-center gap-1.5 text-xs text-muted">
            <Users className="size-3.5" aria-hidden />
            {memberCount} member{memberCount === 1 ? "" : "s"}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
