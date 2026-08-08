"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { CodeBlock } from "@/components/code/code-block";
import { cn } from "@/lib/utils";
import type { ChatMessage as ChatMessageType } from "@/types/chat";

export interface ChatMessageBubbleProps {
  message: ChatMessageType;
}

export function ChatMessageBubble({ message }: ChatMessageBubbleProps) {
  const isUser = message.role === "USER";
  return (
    <div
      className={cn("flex w-full", isUser ? "justify-end" : "justify-start")}
    >
      <div
        className={cn(
          "max-w-[85%] rounded-lg border px-3 py-2 text-sm leading-relaxed",
          isUser
            ? "border-primary/40 bg-primary/15 text-text"
            : "border-border bg-surface text-text",
        )}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{message.content}</p>
        ) : (
          <div className="prose prose-invert prose-sm max-w-none prose-pre:bg-transparent prose-code:text-primary">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ className, children, ...props }) {
                  const text = String(children).replace(/\n$/, "");
                  const match = /language-(\w+)/.exec(className || "");
                  const isBlock = Boolean(match) || text.includes("\n");
                  if (!isBlock) {
                    return (
                      <code
                        className="rounded bg-accent px-1 py-0.5 font-mono text-[12px] text-primary"
                        {...props}
                      >
                        {text}
                      </code>
                    );
                  }
                  return (
                    <CodeBlock
                      code={text}
                      language={match?.[1] ?? "text"}
                      showLineNumbers={false}
                      className="my-2"
                    />
                  );
                },
                a({ href, children }) {
                  return (
                    <a
                      href={href}
                      className="text-primary underline"
                      rel="noreferrer"
                      target="_blank"
                    >
                      {children}
                    </a>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
}
