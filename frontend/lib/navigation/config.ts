import type { LucideIcon } from "lucide-react";
import {
  Activity,
  BarChart3,
  Bot,
  Building2,
  FileText,
  FolderGit2,
  LayoutDashboard,
  Plug,
  Settings,
  ShieldCheck,
  Users,
  UsersRound,
} from "lucide-react";

export interface NavItem {
  title: string;
  href: string;
  icon: LucideIcon;
  label?: string;
}

export interface NavSection {
  title?: string;
  items: NavItem[];
}

export const mainNavigation: NavSection[] = [
  {
    items: [
      { title: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { title: "Projects", href: "/projects", icon: FolderGit2 },
      { title: "Reviews", href: "/reviews", icon: ShieldCheck },
      { title: "Reports", href: "/reports", icon: FileText },
      { title: "AI Chat", href: "/ai-chat", icon: Bot },
      { title: "Analytics", href: "/analytics", icon: BarChart3 },
    ],
  },
  {
    title: "Organization",
    items: [
      { title: "Organization", href: "/organization", icon: Building2 },
      { title: "Members", href: "/organization/members", icon: Users },
      { title: "Teams", href: "/organization/teams", icon: UsersRound },
      { title: "Activity", href: "/organization/activity", icon: Activity },
    ],
  },
  {
    title: "Workspace",
    items: [
      { title: "Settings", href: "/settings", icon: Settings },
      { title: "Integrations", href: "/integrations", icon: Plug },
      { title: "Org settings", href: "/organization/settings", icon: Settings },
    ],
  },
];

export const brand = {
  name: "CodeGuardian AI",
  shortName: "CodeGuardian",
  mark: "CG",
} as const;
