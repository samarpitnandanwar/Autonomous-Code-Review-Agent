"use client";

import dynamic from "next/dynamic";

import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => <Skeleton className="h-full min-h-[240px] w-full rounded-lg" />,
});

export interface CodeViewerProps {
  value: string;
  language?: string;
  path?: string;
  readOnly?: boolean;
  className?: string;
  height?: string | number;
}

/**
 * Read-only Monaco-backed code viewer.
 * Full review editor (line navigation, findings highlights) arrives in Phase 7.
 */
export function CodeViewer({
  value,
  language = "python",
  path,
  readOnly = true,
  className,
  height = 320,
}: CodeViewerProps) {
  return (
    <div
      className={cn(
        "overflow-hidden rounded-lg border border-border bg-[#0A0F1C]",
        className,
      )}
    >
      {path ? (
        <div className="border-b border-border px-3 py-2 font-mono text-xs text-muted">
          {path}
        </div>
      ) : null}
      <MonacoEditor
        height={height}
        language={language}
        value={value}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          renderLineHighlight: "line",
          padding: { top: 12 },
          wordWrap: "on",
          automaticLayout: true,
        }}
      />
    </div>
  );
}
