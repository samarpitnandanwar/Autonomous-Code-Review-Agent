"use client";

import { useEffect, useState } from "react";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/config";
import { azureDevOpsService } from "@/services/azure-devops";
import type { AzureOrganization } from "@/types/azure-devops";

interface AzureOrganizationPickerProps {
  value: string;
  onChange: (organization: string) => void;
}

export function AzureOrganizationPicker({
  value,
  onChange,
}: AzureOrganizationPickerProps) {
  const [items, setItems] = useState<AzureOrganization[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await azureDevOpsService.getOrganizations();
        if (cancelled) return;
        setItems(result.items);
        if (!value && result.items[0]) {
          onChange(result.items[0].account_name);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof ApiError
              ? err.message
              : "Unable to load Azure DevOps organizations.",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (loading) return <Skeleton className="h-10 w-full" />;
  if (error) return <p className="text-sm text-danger">{error}</p>;
  if (items.length === 0) {
    return (
      <p className="text-sm text-muted">
        No Azure DevOps organizations were found for this account.
      </p>
    );
  }

  return (
    <div className="space-y-2">
      <Label className="normal-case tracking-normal text-sm">Organization</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger aria-label="Select organization">
          <SelectValue placeholder="Select organization" />
        </SelectTrigger>
        <SelectContent>
          {items.map((org) => (
            <SelectItem key={org.account_id || org.account_name} value={org.account_name}>
              {org.account_name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
