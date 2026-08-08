import { Card, CardContent } from "@/components/ui/card";
import { FindingSeverityBadge } from "@/components/reviews/finding-severity-badge";
import type { FindingSummary } from "@/lib/mock-data/types";
import { cn } from "@/lib/utils";

export interface FindingCardProps {
  finding: FindingSummary;
  selected?: boolean;
  onSelect?: (id: string) => void;
  className?: string;
}

export function FindingCard({
  finding,
  selected = false,
  onSelect,
  className,
}: FindingCardProps) {
  return (
    <button
      type="button"
      onClick={() => onSelect?.(finding.id)}
      className={cn("w-full text-left", className)}
      aria-pressed={selected}
    >
      <Card
        className={cn(
          "transition-colors hover:border-primary/40",
          selected && "border-primary/60 bg-primary/5",
        )}
      >
        <CardContent className="space-y-3 p-4">
          <div className="flex items-start justify-between gap-3">
            <FindingSeverityBadge severity={finding.severity} />
            <span className="text-xs text-muted">{finding.category}</span>
          </div>
          <h3 className="text-sm font-medium text-text">{finding.title}</h3>
          <p className="text-xs text-muted">{finding.description}</p>
          <p className="font-mono text-xs text-muted">
            {finding.file}:{finding.line}
          </p>
        </CardContent>
      </Card>
    </button>
  );
}
