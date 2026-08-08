"use client";

import { ChatMessageBubble } from "@/components/chat/chat-message";
import { TypingIndicator } from "@/components/chat/typing-indicator";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";

export interface ChatMessageListProps {
  messages: ChatMessage[];
  thinking?: boolean;
  className?: string;
}

export function ChatMessageList({
  messages,
  thinking = false,
  className,
}: ChatMessageListProps) {
  return (
    <div className={cn("space-y-3 overflow-y-auto pr-1", className)}>
      {messages.map((message) => (
        <ChatMessageBubble key={message.id} message={message} />
      ))}
      {thinking ? <TypingIndicator /> : null}
    </div>
  );
}
