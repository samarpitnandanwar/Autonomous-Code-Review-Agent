import { EmptyState } from "@/components/ui/empty-state";
import { FileText } from "lucide-react";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Reports" };

export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Reports</h1>
        <p className="mt-1 text-sm text-muted">
          Downloadable HTML, PDF, and JSON reports arrive in Phase 9.
        </p>
      </div>
      <EmptyState
        icon={FileText}
        title="No reports generated"
        description="Run a review to produce executive summaries and detailed findings."
      />
    </div>
  );
}
