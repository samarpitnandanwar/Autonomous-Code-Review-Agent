import { redirect } from "next/navigation";

export const metadata = { title: "Analytics" };

/** Platform analytics lives on /reports (Phase 9). */
export default function AnalyticsPage() {
  redirect("/reports");
}
