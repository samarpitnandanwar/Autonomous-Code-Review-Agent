import type { FindingSeverity, FindingSource, ReviewStatus } from "@/types/platform";

export const TERMINAL_REVIEW_STATUSES: ReviewStatus[] = [
  "completed",
  "partial",
  "failed",
  "cancelled",
];

export const IN_FLIGHT_REVIEW_STATUSES: ReviewStatus[] = [
  "queued",
  "preparing",
  "scanning",
  "analyzing",
  "aggregating",
];

export const REVIEW_STATUS_DESCRIPTIONS: Record<ReviewStatus, string> = {
  queued: "Review is waiting to start.",
  preparing: "Preparing the source workspace...",
  scanning: "Scanning project files...",
  analyzing: "AI agents are analyzing your code...",
  aggregating: "Combining findings and calculating quality scores...",
  completed: "Review completed.",
  partial: "Review completed with limited AI analysis.",
  failed: "Review could not be completed.",
  cancelled: "Review cancelled.",
};

export function getReviewStatusDescription(status: ReviewStatus): string {
  return REVIEW_STATUS_DESCRIPTIONS[status];
}

export interface FindingFiltersState {
  severity: FindingSeverity | null;
  category: string | null;
  source: FindingSource | null;
  file: string | null;
  query: string;
}

export function filterFindings<
  T extends {
    title: string;
    description: string;
    file_path: string;
    rule_id?: string | null;
    severity: FindingSeverity;
    category: string;
    source?: FindingSource | string | null;
  },
>(items: T[], filters: FindingFiltersState): T[] {
  const query = filters.query.trim().toLowerCase();
  return items.filter((item) => {
    if (filters.severity && item.severity !== filters.severity) return false;
    if (filters.category && item.category !== filters.category) return false;
    if (filters.source && item.source !== filters.source) return false;
    if (filters.file && item.file_path !== filters.file) return false;
    if (!query) return true;
    const haystack = [
      item.title,
      item.description,
      item.file_path,
      item.rule_id ?? "",
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
}
