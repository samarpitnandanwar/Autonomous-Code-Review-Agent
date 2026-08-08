"use client";

import { Toaster as SonnerToaster, toast } from "sonner";

export function Toaster() {
  return (
    <SonnerToaster
      theme="dark"
      position="top-right"
      toastOptions={{
        classNames: {
          toast:
            "border border-border bg-surface text-text shadow-md",
          description: "text-muted",
          actionButton: "bg-primary text-white",
          cancelButton: "bg-accent text-muted",
        },
      }}
    />
  );
}

export { toast };
