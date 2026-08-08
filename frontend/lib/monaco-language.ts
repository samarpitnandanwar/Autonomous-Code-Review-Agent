/**
 * Map project / detection language labels to Monaco language ids.
 * Keep this as the single source of truth for the review viewer.
 */
const LANGUAGE_TO_MONACO: Record<string, string> = {
  python: "python",
  "c#": "csharp",
  csharp: "csharp",
  javascript: "javascript",
  typescript: "typescript",
  java: "java",
  go: "go",
  rust: "rust",
  "c++": "cpp",
  cpp: "cpp",
  php: "php",
  kotlin: "kotlin",
  json: "json",
  markdown: "markdown",
  html: "html",
  css: "css",
  yaml: "yaml",
  yml: "yaml",
  xml: "xml",
  sql: "sql",
  shell: "shell",
  bash: "shell",
};

const EXTENSION_TO_MONACO: Record<string, string> = {
  py: "python",
  cs: "csharp",
  js: "javascript",
  jsx: "javascript",
  mjs: "javascript",
  cjs: "javascript",
  ts: "typescript",
  tsx: "typescript",
  java: "java",
  go: "go",
  rs: "rust",
  cpp: "cpp",
  cc: "cpp",
  cxx: "cpp",
  hpp: "cpp",
  php: "php",
  kt: "kotlin",
  kts: "kotlin",
  json: "json",
  md: "markdown",
  html: "html",
  css: "css",
  yml: "yaml",
  yaml: "yaml",
  xml: "xml",
  sql: "sql",
  sh: "shell",
  bash: "shell",
};

export function toMonacoLanguage(
  languageOrPath?: string | null,
  fallback = "plaintext",
): string {
  if (!languageOrPath) return fallback;
  const value = languageOrPath.trim();
  if (!value) return fallback;

  const lower = value.toLowerCase();
  if (LANGUAGE_TO_MONACO[lower]) {
    return LANGUAGE_TO_MONACO[lower];
  }

  const base = value.includes("/") ? value.split("/").pop() ?? value : value;
  if (base.includes(".")) {
    const ext = base.split(".").pop()?.toLowerCase() ?? "";
    if (EXTENSION_TO_MONACO[ext]) {
      return EXTENSION_TO_MONACO[ext];
    }
  }

  return fallback;
}
