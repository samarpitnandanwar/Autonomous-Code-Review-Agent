import { Suspense } from "react";

import AcceptInvitationPage from "./accept-invitation-content";

export const metadata = { title: "Accept invitation" };

export default function Page() {
  return (
    <Suspense
      fallback={
        <div className="p-8 text-center text-sm text-muted">
          Loading invitation…
        </div>
      }
    >
      <AcceptInvitationPage />
    </Suspense>
  );
}
