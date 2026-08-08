"use client";

import { Plus } from "lucide-react";

import { ConversationItem } from "@/components/chat/conversation-item";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { cn } from "@/lib/utils";
import type { ChatConversation } from "@/types/chat";

export interface ConversationListProps {
  conversations: ChatConversation[];
  activeId?: string | null;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onDelete: (id: string) => void;
  creating?: boolean;
  className?: string;
}

export function ConversationList({
  conversations,
  activeId,
  onSelect,
  onCreate,
  onDelete,
  creating = false,
  className,
}: ConversationListProps) {
  return (
    <div className={cn("flex h-full flex-col gap-3", className)}>
      <Button type="button" size="sm" onClick={onCreate} disabled={creating}>
        <Plus className="size-4" />
        {creating ? "Creating…" : "New chat"}
      </Button>
      <div className="cg-scrollbar min-h-0 flex-1 space-y-2 overflow-y-auto">
        {conversations.length === 0 ? (
          <EmptyState
            title="No conversations"
            description="Start a chat with project or review context."
          />
        ) : (
          conversations.map((item) => (
            <ConversationItem
              key={item.id}
              conversation={item}
              active={item.id === activeId}
              onSelect={onSelect}
              onDelete={onDelete}
            />
          ))
        )}
      </div>
    </div>
  );
}
