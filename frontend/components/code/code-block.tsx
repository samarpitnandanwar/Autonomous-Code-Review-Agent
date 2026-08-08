"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

import { IconButton } from "@/components/ui/icon-button";
import { cn } from "@/lib/utils";

export interface CodeBlockProps {
  code: string;
  language?: string;
  className?: string;
  showLineNumbers?: boolean;
}

export function CodeBlock({
  code,
  language = "text",
  className,
  showLineNumbers = true,
}: CodeBlockProps) {
  const [copied, setCopied] = useState(false);
  const lines = code.replace(/\n$/, "").split("\n");

  async function handleCopy() {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div
      className={cn(
        "overflow-hidden rounded-lg border border-border bg-[#0A0F1C]",
        className,
      )}
    >
      <div className="flex items-center justify-between border-b border-border px-3 py-2">
        <span className="font-mono text-xs uppercase tracking-wide text-muted">
          {language}
        </span>
        <IconButton label={copied ? "Copied" : "Copy code"} onClick={handleCopy}>
          {copied ? <Check className="size-4 text-success" /> : <Copy className="size-4" />}
        </IconButton>
      </div>
      <pre className="cg-scrollbar overflow-auto p-4 text-sm leading-6">
        <code className="font-mono text-[13px] text-text">
          {lines.map((line, index) => (
            <span key={`line-${index}`} className="block">
              {showLineNumbers ? (
                <span className="mr-4 inline-block w-8 select-none text-right text-muted">
                  {index + 1}
                </span>
              ) : null}
              <span>{line || " "}</span>
            </span>
          ))}
        </code>
      </pre>
    </div>
  );
}
