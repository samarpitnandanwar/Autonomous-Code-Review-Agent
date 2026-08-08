"use client";

import type { ReactNode } from "react";

import { Sidebar } from "@/components/layout/sidebar";
import { TopNavbar } from "@/components/layout/top-navbar";
import type { BreadcrumbItem } from "@/components/ui/breadcrumb";
import { useUIStore } from "@/store/ui-store";
import { cn } from "@/lib/utils";

export interface AppShellProps {
  children: ReactNode;
  breadcrumbs?: BreadcrumbItem[];
}

export function AppShell({ children, breadcrumbs }: AppShellProps) {
  const sidebarCollapsed = useUIStore((state) => state.sidebarCollapsed);

  return (
    <div className="min-h-screen bg-background">
      <Sidebar />
      <div
        className={cn(
          "min-h-screen transition-[padding] duration-200",
          "lg:pl-[var(--sidebar-width)]",
          sidebarCollapsed && "lg:pl-[var(--sidebar-width-collapsed)]",
        )}
      >
        <TopNavbar breadcrumbs={breadcrumbs} />
        <main className="px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
