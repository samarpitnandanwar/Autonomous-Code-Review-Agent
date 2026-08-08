import Link from "next/link";
import type { ReactNode } from "react";

import { brand } from "@/lib/navigation/config";
import { cn } from "@/lib/utils";

export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(59,130,246,0.14),_transparent_55%)]"
      />
      <div className="relative z-10 w-full max-w-md space-y-6">
        <div className="text-center">
          <Link href="/" className="inline-flex items-center gap-2.5">
            <div className="flex size-10 items-center justify-center rounded-md border border-border bg-card font-mono text-sm font-semibold text-primary">
              {brand.mark}
            </div>
            <span className="text-lg font-semibold text-text">{brand.name}</span>
          </Link>
          <h1 className="mt-6 text-2xl font-semibold tracking-tight text-text">
            {title}
          </h1>
          <p className={cn("mt-2 text-sm text-muted")}>{subtitle}</p>
        </div>

        <div className="rounded-lg border border-border bg-card p-6 shadow-none">
          {children}
        </div>

        {footer ? (
          <div className="text-center text-sm text-muted">{footer}</div>
        ) : null}
      </div>
    </div>
  );
}
