"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { getOrganizationRoleLabel } from "@/lib/organization-ui";
import type { OrganizationRole } from "@/types/organization";

const ASSIGNABLE_ROLES: OrganizationRole[] = ["ADMIN", "MEMBER"];

export interface MemberRoleSelectorProps {
  value: OrganizationRole;
  onChange: (role: OrganizationRole) => void;
  disabled?: boolean;
  allowOwner?: boolean;
  className?: string;
}

export function MemberRoleSelector({
  value,
  onChange,
  disabled = false,
  allowOwner = false,
  className,
}: MemberRoleSelectorProps) {
  const roles = allowOwner
    ? (["OWNER", "ADMIN", "MEMBER"] as OrganizationRole[])
    : ASSIGNABLE_ROLES;

  return (
    <Select
      value={value}
      onValueChange={(next) => onChange(next as OrganizationRole)}
      disabled={disabled}
    >
      <SelectTrigger className={className} aria-label="Member role">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {roles.map((role) => (
          <SelectItem key={role} value={role}>
            {getOrganizationRoleLabel(role)}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
