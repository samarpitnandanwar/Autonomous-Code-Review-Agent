"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { PanelLeftClose, PanelLeftOpen, X } from "lucide-react";

import { IconButton } from "@/components/ui/icon-button";
import { Separator } from "@/components/ui/separator";
import { brand, mainNavigation } from "@/lib/navigation/config";
import { OrganizationSwitcher } from "@/components/organization/organization-switcher";
import { useUIStore } from "@/store/ui-store";
import { cn } from "@/lib/utils";

export function Sidebar() {
  const pathname = usePathname();
  const {
    sidebarCollapsed,
    toggleSidebar,
    mobileSidebarOpen,
    setMobileSidebarOpen,
  } = useUIStore();

  return (
    <>
      {mobileSidebarOpen ? (
        <button
          type="button"
          aria-label="Close navigation overlay"
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setMobileSidebarOpen(false)}
        />
      ) : null}

      <aside
        aria-label="Primary"
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex flex-col border-r border-border bg-surface transition-all duration-200",
          "w-[var(--sidebar-width)]",
          sidebarCollapsed && "lg:w-[var(--sidebar-width-collapsed)]",
          mobileSidebarOpen
            ? "translate-x-0"
            : "-translate-x-full lg:translate-x-0",
        )}
      >
        <div className="flex h-[var(--navbar-height)] items-center justify-between gap-2 border-b border-border px-3">
          <Link
            href="/dashboard"
            className="flex min-w-0 items-center gap-2.5"
            onClick={() => setMobileSidebarOpen(false)}
          >
            <div className="flex size-8 shrink-0 items-center justify-center rounded-md border border-border bg-card font-mono text-xs font-semibold text-primary">
              {brand.mark}
            </div>
            <div
              className={cn(
                "min-w-0 transition-opacity",
                sidebarCollapsed && "lg:hidden",
              )}
            >
              <p className="truncate text-sm font-semibold text-text">
                {brand.name}
              </p>
              <p className="truncate text-[11px] text-muted">Code review platform</p>
            </div>
          </Link>
          <div className="flex items-center gap-1">
            <IconButton
              label="Close sidebar"
              className="lg:hidden"
              onClick={() => setMobileSidebarOpen(false)}
            >
              <X className="size-4" />
            </IconButton>
            <IconButton
              label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="hidden lg:inline-flex"
              onClick={toggleSidebar}
            >
              {sidebarCollapsed ? (
                <PanelLeftOpen className="size-4" />
              ) : (
                <PanelLeftClose className="size-4" />
              )}
            </IconButton>
          </div>
        </div>

        <OrganizationSwitcher />

        <nav className="cg-scrollbar flex-1 overflow-y-auto px-2 py-3">
          {mainNavigation.map((section, sectionIndex) => (
            <div key={section.title ?? `section-${sectionIndex}`} className="mb-4">
              {section.title ? (
                <p
                  className={cn(
                    "mb-2 px-2 text-[11px] font-medium uppercase tracking-wider text-muted",
                    sidebarCollapsed && "lg:text-center lg:px-0",
                  )}
                >
                  {sidebarCollapsed ? (
                    <span className="hidden lg:inline">•</span>
                  ) : null}
                  <span className={cn(sidebarCollapsed && "lg:hidden")}>
                    {section.title}
                  </span>
                </p>
              ) : null}
              <ul className="space-y-1">
                {section.items.map((item) => {
                  const active =
                    pathname === item.href ||
                    pathname.startsWith(`${item.href}/`);
                  const Icon = item.icon;
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        title={item.title}
                        onClick={() => setMobileSidebarOpen(false)}
                        className={cn(
                          "flex items-center gap-3 rounded-md px-2.5 py-2 text-sm transition-colors",
                          active
                            ? "bg-primary/15 text-text"
                            : "text-muted hover:bg-accent hover:text-text",
                          sidebarCollapsed && "lg:justify-center lg:px-2",
                        )}
                        aria-current={active ? "page" : undefined}
                      >
                        <Icon className="size-4 shrink-0" aria-hidden />
                        <span
                          className={cn(
                            "truncate",
                            sidebarCollapsed && "lg:hidden",
                          )}
                        >
                          {item.title}
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
              {sectionIndex < mainNavigation.length - 1 ? (
                <Separator className="mt-4" />
              ) : null}
            </div>
          ))}
        </nav>
      </aside>
    </>
  );
}
