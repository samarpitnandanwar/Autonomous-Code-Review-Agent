import { FindingList } from "@/components/reviews/finding-list";
import { CodeViewer } from "@/components/code/code-viewer";
import { mockCodeSample, mockFindings } from "@/lib/mock-data";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Reviews" };

export default function ReviewsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Reviews</h1>
        <p className="mt-1 text-sm text-muted">
          Findings and code viewer primitives for the review experience.
        </p>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <FindingList findings={mockFindings} />
        <CodeViewer
          value={mockCodeSample}
          language="python"
          path="services/quality.py"
          height={420}
        />
      </div>
    </div>
  );
}
