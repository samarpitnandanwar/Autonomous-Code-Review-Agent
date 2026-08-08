import {
  mockActivity,
  mockCodeSample,
  mockDashboardMetrics,
  mockFindings,
  mockIssueDistribution,
  mockLanguageDistribution,
  mockProjects,
  mockQualityTrend,
  mockReviewActivity,
  mockReviews,
} from "@/lib/mock-data";
import { MetricCard } from "@/components/dashboard/metric-card";
import { ProjectCard } from "@/components/projects/project-card";
import { FindingList } from "@/components/reviews/finding-list";
import { QualityTrendChart } from "@/components/charts/quality-trend-chart";
import { ReviewActivityChart } from "@/components/charts/review-activity-chart";
import { IssueDistributionChart } from "@/components/charts/issue-distribution-chart";
import { LanguageDistributionChart } from "@/components/charts/language-distribution-chart";
import { CodeBlock } from "@/components/code/code-block";
import { RecentReviewsTable } from "@/components/dashboard/recent-reviews-table";
import { DashboardClientControls } from "@/components/dashboard/dashboard-client-controls";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { typography } from "@/lib/constants/design-tokens";
import { formatRelativeTime } from "@/lib/utils";

export const metadata = {
  title: "Dashboard",
};

export default function DashboardPage() {
  return (
    <div className="space-y-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-2">
          <h1 className={typography.pageTitle}>Good morning, Developer</h1>
          <p className="max-w-2xl text-sm text-muted sm:text-base">
            Here&apos;s what&apos;s happening across your projects.
          </p>
        </div>
        <DashboardClientControls />
      </header>

      <section
        aria-label="Key metrics"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {mockDashboardMetrics.map((metric) => (
          <MetricCard
            key={metric.id}
            title={metric.title}
            value={metric.value}
            description={metric.description}
            trend={metric.trend}
            trendDirection={metric.trendDirection}
            icon={metric.icon}
            status={metric.status}
          />
        ))}
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className={typography.sectionTitle}>Recent projects</h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {mockProjects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                href="/projects"
              />
            ))}
          </div>
        </div>
        <IssueDistributionChart data={mockIssueDistribution} />
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <QualityTrendChart data={mockQualityTrend} />
        <ReviewActivityChart data={mockReviewActivity} />
      </section>

      <section className="grid gap-4 xl:grid-cols-3">
        <RecentReviewsTable reviews={mockReviews} />
        <Card>
          <CardHeader>
            <CardTitle>Activity</CardTitle>
            <p className="text-xs text-muted">Recent workspace events</p>
          </CardHeader>
          <CardContent>
            <ul className="space-y-4">
              {mockActivity.map((item) => (
                <li key={item.id} className="border-l border-border pl-3">
                  <p className="text-sm font-medium text-text">{item.title}</p>
                  <p className="text-xs text-muted">{item.description}</p>
                  <p className="mt-1 text-[11px] text-muted">
                    {formatRelativeTime(item.timestamp)}
                  </p>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <LanguageDistributionChart data={mockLanguageDistribution} />
        <Card>
          <CardHeader>
            <CardTitle>Design system preview</CardTitle>
            <p className="text-xs text-muted">
              Findings list and code block primitives
            </p>
          </CardHeader>
          <CardContent className="space-y-4">
            <FindingList findings={mockFindings.slice(0, 3)} />
            <CodeBlock code={mockCodeSample} language="python" />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
