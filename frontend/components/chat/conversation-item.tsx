"use client";

import { MessageSquare, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { formatRelativeTime } from "@/lib/utils";
import { cn } from "@/lib/utils";
import type { ChatConversation } from "@/types/chat";

export interface ConversationItemProps {
  conversation: ChatConversation;
  active?: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ConversationItem({
  conversation,
  active = false,
  onSelect,
  onDelete,
}: ConversationItemProps) {
  return (
    <div
      className={cn(
        "group flex items-start gap-2 rounded-md border px-2 py-2 transition-colors",
        active ? "border-primary/50 bg-primary/10" : "border-border hover:border-primary/30",
      )}
    >
      <button
        type="button"
        className="min-w-0 flex-1 text-left"
        onClick={() => onSelect(conversation.id)}
      >
        <div className="flex items-center gap-2">
          <MessageSquare className="size-3.5 shrink-0 text-muted" />
          <p className="truncate text-sm font-medium text-text">
            {conversation.title}
          </p>
        </div>
        <p className="mt-1 truncate text-[11px] text-muted">
          {conversation.project_name || "No project"}
          {" · "}
          {formatRelativeTime(conversation.updated_at)}
        </p>
      </button>
      <Button
        type="button"
        size="sm"
        variant="ghost"
        className="opacity-0 group-hover:opacity-100"
        onClick={() => onDelete(conversation.id)}
        aria-label="Delete conversation"
      >
        <Trash2 className="size-3.5" />
      </Button>
    </div>
  );
}
