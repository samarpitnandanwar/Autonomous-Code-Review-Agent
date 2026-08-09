"use client";

import type { ReactNode } from "react";
import { usePathname } from "next/navigation";

import { AppShell } from "@/components/layout/app-shell";
import type { BreadcrumbItem } from "@/components/ui/breadcrumb";

const titleMap: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/projects": "Projects",
  "/reviews": "Reviews",
  "/reports": "Reports",
  "/ai-chat": "AI Chat",
  "/analytics": "Analytics",
  "/settings": "Settings",
  "/profile": "Profile",
  "/integrations": "Integrations",
  "/organization": "Organization",
  "/organization/members": "Members",
  "/organization/teams": "Teams",
  "/organization/activity": "Activity",
  "/organization/settings": "Organization settings",
  "/invitations/accept": "Accept invitation",
};

export default function DashboardGroupLayout({
  children,
}: {
  children: ReactNode;
}) {
  const pathname = usePathname();
  const current = titleMap[pathname] ?? "Workspace";
  const breadcrumbs: BreadcrumbItem[] = [
    { label: "Home", href: "/dashboard" },
    { label: current },
  ];

  return <AppShell breadcrumbs={breadcrumbs}>{children}</AppShell>;
}
