import { Suspense } from "react";

import { ReportsView } from "@/components/reports/reports-view";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata = { title: "Project Analytics" };

export default async function ProjectAnalyticsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-72" />
          <Skeleton className="h-72 w-full" />
        </div>
      }
    >
      <ReportsView
        lockedProjectId={projectId}
        title="Project Analytics"
        subtitle="Quality, security, and review activity for this project."
      />
    </Suspense>
  );
}
