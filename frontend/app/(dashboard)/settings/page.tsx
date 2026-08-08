import { EmptyState } from "@/components/ui/empty-state";
import { Settings } from "lucide-react";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Settings" };

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Settings</h1>
        <p className="mt-1 text-sm text-muted">
          Profile and workspace settings will connect in Phase 3+.
        </p>
      </div>
      <EmptyState
        icon={Settings}
        title="Settings shell ready"
        description="Authentication and preference persistence are intentionally deferred."
      />
    </div>
  );
}
