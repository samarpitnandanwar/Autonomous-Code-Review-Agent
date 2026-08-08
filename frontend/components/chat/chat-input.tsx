"use client";

import { useState } from "react";
import { Send } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";

export interface ChatInputProps {
  disabled?: boolean;
  sending?: boolean;
  onSend: (content: string) => Promise<void> | void;
  placeholder?: string;
  className?: string;
}

export function ChatInput({
  disabled = false,
  sending = false,
  onSend,
  placeholder = "Ask CodeGuardian…",
  className,
}: ChatInputProps) {
  const [value, setValue] = useState("");

  async function submit() {
    const content = value.trim();
    if (!content || disabled || sending) return;
    setValue("");
    await onSend(content);
  }

  return (
    <div className={cn("flex items-end gap-2", className)}>
      <Textarea
        value={value}
        onChange={(event) => setValue(event.target.value)}
        placeholder={placeholder}
        disabled={disabled || sending}
        rows={2}
        className="min-h-[64px] resize-none"
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            void submit();
          }
        }}
      />
      <Button
        type="button"
        disabled={disabled || sending || !value.trim()}
        onClick={() => void submit()}
      >
        <Send className="size-4" />
        {sending ? "Sending…" : "Send"}
      </Button>
    </div>
  );
}
