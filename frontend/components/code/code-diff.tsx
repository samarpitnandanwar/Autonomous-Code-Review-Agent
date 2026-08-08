"use client";

import dynamic from "next/dynamic";

import { Skeleton } from "@/components/ui/skeleton";
import { toMonacoLanguage } from "@/lib/monaco-language";
import { cn } from "@/lib/utils";

const MonacoDiffEditor = dynamic(
  () => import("@monaco-editor/react").then((mod) => mod.DiffEditor),
  {
    ssr: false,
    loading: () => <Skeleton className="h-[280px] w-full rounded-lg" />,
  },
);

export interface CodeDiffProps {
  original: string;
  suggested: string;
  language?: string;
  className?: string;
  height?: string | number;
}

/**
 * Read-only Monaco diff for suggested fixes.
 * Does not apply changes to repository files.
 */
export function CodeDiff({
  original,
  suggested,
  language = "plaintext",
  className,
  height = 280,
}: CodeDiffProps) {
  const monacoLanguage = toMonacoLanguage(language);

  return (
    <div
      className={cn(
        "overflow-hidden rounded-lg border border-border bg-[#0A0F1C]",
        className,
      )}
    >
      <div className="grid grid-cols-2 border-b border-border text-xs text-muted">
        <p className="px-3 py-2">Original</p>
        <p className="border-l border-border px-3 py-2">Suggested</p>
      </div>
      <MonacoDiffEditor
        height={height}
        language={monacoLanguage}
        original={original}
        modified={suggested}
        theme="vs-dark"
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          fontSize: 12,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          originalEditable: false,
        }}
      />
    </div>
  );
}
