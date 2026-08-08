import { Suspense } from "react";

import { ChatLayout } from "@/components/chat/chat-layout";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata = { title: "AI Chat" };

export default function AiChatPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-[32rem] w-full" />
        </div>
      }
    >
      <ChatLayout />
    </Suspense>
  );
}
