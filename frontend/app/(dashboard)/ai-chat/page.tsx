import { EmptyState } from "@/components/ui/empty-state";
import { Bot } from "lucide-react";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "AI Chat" };

export default function AiChatPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>AI Chat</h1>
        <p className="mt-1 text-sm text-muted">
          Project-aware assistant UI lands in Phase 8.
        </p>
      </div>
      <EmptyState
        icon={Bot}
        title="Assistant coming soon"
        description="Ask about unsafe code, refactors, and generated tests once chat is enabled."
      />
    </div>
  );
}
