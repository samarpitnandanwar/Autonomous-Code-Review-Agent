import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Bot,
  FileText,
  FolderGit2,
  LayoutDashboard,
  Plug,
  Settings,
  ShieldCheck,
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
    title: "Workspace",
    items: [
      { title: "Settings", href: "/settings", icon: Settings },
      { title: "Integrations", href: "/integrations", icon: Plug },
    ],
  },
];

export const brand = {
  name: "CodeGuardian AI",
  shortName: "CodeGuardian",
  mark: "CG",
} as const;
