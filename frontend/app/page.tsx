import Link from "next/link";

import { Button } from "@/components/ui/button";
import { StatusPanel } from "@/components/dashboard/status-panel";
import { getPlatformHealth } from "@/services/health";
import { env } from "@/lib/env";
import { brand } from "@/lib/navigation/config";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const health = await getPlatformHealth();

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(59,130,246,0.14),_transparent_55%)]"
      />

      <header className="relative z-10 border-b border-border/80 bg-surface/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-md border border-border bg-card font-mono text-sm font-semibold text-primary">
              {brand.mark}
            </div>
            <div>
              <p className="text-sm font-semibold tracking-wide text-text">
                {brand.name}
              </p>
              <p className="text-xs text-muted">Phase 3 · Authentication</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button asChild variant="outline">
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild>
              <Link href="/register">Create account</Link>
            </Button>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto flex w-full max-w-6xl flex-col gap-10 px-6 py-16">
        <section className="max-w-3xl space-y-4">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-primary">
            Autonomous code review platform
          </p>
          <h1 className="text-4xl font-semibold tracking-tight text-text sm:text-5xl">
            {brand.name}
          </h1>
          <p className="max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
            Professional developer experience for security, quality,
            performance, and architecture reviews — built on the Phase 1
            foundation.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button asChild>
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild variant="outline">
              <Link href="/register">Create account</Link>
            </Button>
            <Button asChild variant="ghost">
              <Link href="/dashboard">Open platform</Link>
            </Button>
          </div>
        </section>

        <StatusPanel health={health} />

        <p className="text-xs text-muted">
          Backend docs:{" "}
          <a className="text-primary hover:underline" href={`${env.apiUrl}/docs`}>
            {env.apiUrl}/docs
          </a>
        </p>
      </main>
    </div>
  );
}
