import { EmptyState } from "@/components/ui/empty-state";
import { Plug } from "lucide-react";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Integrations" };

export default function IntegrationsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Integrations</h1>
        <p className="mt-1 text-sm text-muted">
          GitHub and Azure DevOps providers are reserved for later phases.
        </p>
      </div>
      <EmptyState
        icon={Plug}
        title="No integrations connected"
        description="Provider interfaces will appear here without changing the monorepo architecture."
      />
    </div>
  );
}
