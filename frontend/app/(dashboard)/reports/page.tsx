import { Suspense } from "react";

import { ReportsView } from "@/components/reports/reports-view";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata = { title: "Reports & Analytics" };

export default function ReportsPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-72" />
          <Skeleton className="h-72 w-full" />
        </div>
      }
    >
      <ReportsView />
    </Suspense>
  );
}
