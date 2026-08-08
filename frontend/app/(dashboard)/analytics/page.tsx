import { ReviewActivityChart } from "@/components/charts/review-activity-chart";
import { QualityTrendChart } from "@/components/charts/quality-trend-chart";
import { LanguageDistributionChart } from "@/components/charts/language-distribution-chart";
import {
  mockLanguageDistribution,
  mockQualityTrend,
  mockReviewActivity,
} from "@/lib/mock-data";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Analytics" };

export default function AnalyticsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Analytics</h1>
        <p className="mt-1 text-sm text-muted">
          Platform trends using Phase 2 chart primitives (mock data).
        </p>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <QualityTrendChart data={mockQualityTrend} />
        <ReviewActivityChart data={mockReviewActivity} />
        <div className="xl:col-span-2">
          <LanguageDistributionChart data={mockLanguageDistribution} />
        </div>
      </div>
    </div>
  );
}
