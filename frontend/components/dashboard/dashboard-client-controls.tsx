"use client";

import { Plus, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { toast } from "@/components/ui/toast";

export function DashboardClientControls() {
  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        onClick={() =>
          toast("Design system ready", {
            description: "Phase 2 components are available across the shell.",
          })
        }
      >
        <Sparkles className="size-4" />
        Notify
      </Button>
      <Button
        onClick={() =>
          toast.message("Create project", {
            description: "Project creation arrives in Phase 5.",
          })
        }
      >
        <Plus className="size-4" />
        New project
      </Button>
    </div>
  );
}
