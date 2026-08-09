"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Bell,
  LogOut,
  Menu,
  Moon,
  Search,
  Settings,
  Sun,
  UserRound,
} from "lucide-react";
import { useTheme } from "next-themes";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Breadcrumb, type BreadcrumbItem } from "@/components/ui/breadcrumb";
import { Button } from "@/components/ui/button";
import { CommandMenu } from "@/components/ui/command-menu";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { IconButton } from "@/components/ui/icon-button";
import { SearchInput } from "@/components/ui/search-input";
import { toast } from "@/components/ui/toast";
import { useAuth } from "@/hooks/use-auth";
import { useUIStore } from "@/store/ui-store";

export interface TopNavbarProps {
  breadcrumbs?: BreadcrumbItem[];
}

export function TopNavbar({ breadcrumbs = [] }: TopNavbarProps) {
  const router = useRouter();
  const { user, logout } = useAuth();
  const { setMobileSidebarOpen, commandMenuOpen, setCommandMenuOpen } =
    useUIStore();
  const { resolvedTheme, setTheme } = useTheme();

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandMenuOpen(true);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [setCommandMenuOpen]);

  const displayName = user
    ? `${user.first_name} ${user.last_name}`.trim()
    : "Developer";
  const initials = user
    ? `${user.first_name.charAt(0)}${user.last_name.charAt(0)}`.toUpperCase()
    : "DV";

  async function handleLogout() {
    await logout();
    toast.success("Signed out");
    router.replace("/login");
    router.refresh();
  }

  return (
    <>
      <header className="sticky top-0 z-30 flex h-[var(--navbar-height)] items-center gap-3 border-b border-border bg-surface/90 px-4 backdrop-blur supports-[backdrop-filter]:bg-surface/75">
        <IconButton
          label="Open navigation"
          className="lg:hidden"
          onClick={() => setMobileSidebarOpen(true)}
        >
          <Menu className="size-4" />
        </IconButton>

        <div className="hidden min-w-0 flex-1 md:block">
          {breadcrumbs.length > 0 ? (
            <Breadcrumb items={breadcrumbs} />
          ) : (
            <p className="text-sm text-muted">Workspace</p>
          )}
        </div>

        <div className="ml-auto flex items-center gap-2">
          <div className="hidden w-64 lg:block">
            <SearchInput
              placeholder="Search…"
              readOnly
              onFocus={() => setCommandMenuOpen(true)}
              aria-label="Open global search"
            />
          </div>
          <IconButton
            label="Search"
            className="lg:hidden"
            onClick={() => setCommandMenuOpen(true)}
          >
            <Search className="size-4" />
          </IconButton>

          <IconButton
            label="Toggle theme"
            onClick={() =>
              setTheme(resolvedTheme === "dark" ? "light" : "dark")
            }
          >
            <Sun className="size-4 dark:hidden" />
            <Moon className="hidden size-4 dark:block" />
          </IconButton>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <IconButton label="Notifications">
                <Bell className="size-4" />
              </IconButton>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-72">
              <DropdownMenuLabel>Notifications</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <div className="px-2 py-3 text-sm text-muted">
                No new notifications.
              </div>
            </DropdownMenuContent>
          </DropdownMenu>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                className="h-9 gap-2 px-1.5"
                aria-label="User menu"
              >
                <Avatar className="size-8">
                  <AvatarFallback>{initials}</AvatarFallback>
                </Avatar>
                <span className="hidden text-sm text-text sm:inline">
                  {displayName}
                </span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel>
                <div className="flex flex-col">
                  <span className="text-sm text-text">{displayName}</span>
                  <span className="text-xs font-normal text-muted">
                    {user?.email ?? "developer@codeguardian.ai"}
                  </span>
                </div>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => router.push("/profile")}>
                <UserRound className="size-4" />
                Profile
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => router.push("/settings")}>
                <Settings className="size-4" />
                Settings
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => void handleLogout()}>
                <LogOut className="size-4" />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>

      <CommandMenu open={commandMenuOpen} onOpenChange={setCommandMenuOpen} />
    </>
  );
}
