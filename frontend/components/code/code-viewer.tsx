"use client";

import { useEffect, useRef } from "react";
import dynamic from "next/dynamic";
import type { editor } from "monaco-editor";

import { Skeleton } from "@/components/ui/skeleton";
import { toMonacoLanguage } from "@/lib/monaco-language";
import { cn } from "@/lib/utils";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => <Skeleton className="h-full min-h-[240px] w-full rounded-lg" />,
});

export interface CodeViewerProps {
  value: string;
  language?: string | null;
  path?: string;
  readOnly?: boolean;
  className?: string;
  height?: string | number;
  highlightStart?: number | null;
  highlightEnd?: number | null;
  wordWrap?: "on" | "off";
}

/**
 * Read-only Monaco source viewer with optional finding line decorations.
 */
export function CodeViewer({
  value,
  language,
  path,
  readOnly = true,
  className,
  height = 420,
  highlightStart = null,
  highlightEnd = null,
  wordWrap = "on",
}: CodeViewerProps) {
  const editorRef = useRef<editor.IStandaloneCodeEditor | null>(null);
  const decorationsRef = useRef<string[]>([]);
  const monacoLanguage = toMonacoLanguage(language || path);

  useEffect(() => {
    const instance = editorRef.current;
    if (!instance) return;

    const model = instance.getModel();
    if (!model) return;

    const lineCount = model.getLineCount();
    const start =
      highlightStart != null && highlightStart >= 1 && highlightStart <= lineCount
        ? highlightStart
        : null;
    const endRaw = highlightEnd ?? start;
    const end =
      start != null && endRaw != null
        ? Math.min(Math.max(endRaw, start), lineCount)
        : null;

    if (start == null || end == null) {
      decorationsRef.current = instance.deltaDecorations(decorationsRef.current, []);
      return;
    }

    decorationsRef.current = instance.deltaDecorations(decorationsRef.current, [
      {
        range: {
          startLineNumber: start,
          startColumn: 1,
          endLineNumber: end,
          endColumn: model.getLineMaxColumn(end),
        },
        options: {
          isWholeLine: true,
          className: "cg-finding-line",
          marginClassName: "cg-finding-margin",
          overviewRuler: {
            color: "#3B82F6",
            position: 4,
          },
        },
      },
    ]);

    instance.revealLineInCenter(start);
  }, [value, highlightStart, highlightEnd]);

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
        language={monacoLanguage}
        value={value}
        theme="vs-dark"
        path={path}
        options={{
          readOnly,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          renderLineHighlight: "line",
          padding: { top: 12 },
          wordWrap,
          automaticLayout: true,
          find: {
            addExtraSpaceOnTop: false,
            autoFindInSelection: "never",
          },
          contextmenu: true,
          domReadOnly: readOnly,
        }}
        onMount={(editorInstance) => {
          editorRef.current = editorInstance;
          const model = editorInstance.getModel();
          if (!model) return;
          const lineCount = model.getLineCount();
          const start =
            highlightStart != null &&
            highlightStart >= 1 &&
            highlightStart <= lineCount
              ? highlightStart
              : null;
          if (start != null) {
            editorInstance.revealLineInCenter(start);
          }
        }}
      />
    </div>
  );
}
