"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import {
  ProjectForm,
  formValuesToCreateInput,
  type ProjectFormValues,
} from "@/components/projects/project-form";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Modal } from "@/components/ui/modal";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { projectService } from "@/services/projects";
import type { FindingSeverity, Project } from "@/types/platform";
import { REVIEW_CATEGORIES } from "@/types/platform";

export function ProjectSettingsView() {
  const params = useParams<{ projectId: string }>();
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [defaultSeverity, setDefaultSeverity] =
    useState<FindingSeverity>("INFO");
  const [categories, setCategories] = useState<string[]>([...REVIEW_CATEGORIES]);
  const [archiveOpen, setArchiveOpen] = useState(false);
  const [restoreOpen, setRestoreOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteConfirmation, setDeleteConfirmation] = useState("");

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await projectService.get(params.projectId);
      setProject(data);
      setDefaultSeverity(data.default_severity);
      setCategories(data.enabled_categories);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to load settings.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && params.projectId)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated, params.projectId]);

  async function saveGeneral(values: ProjectFormValues) {
    setSaving(true);
    try {
      const updated = await projectService.update(
        params.projectId,
        formValuesToCreateInput(values),
      );
      setProject(updated);
      toast.success("General settings saved");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to save.");
    } finally {
      setSaving(false);
    }
  }

  async function saveReviewSettings() {
    setSaving(true);
    try {
      const updated = await projectService.update(params.projectId, {
        default_severity: defaultSeverity,
        enabled_categories: categories,
      });
      setProject(updated);
      toast.success("Review settings saved");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to save.");
    } finally {
      setSaving(false);
    }
  }

  async function archiveProject() {
    try {
      const updated = await projectService.archive(params.projectId);
      setProject(updated);
      toast.success("Project archived");
      setArchiveOpen(false);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to archive project.",
      );
    }
  }

  async function restoreProject() {
    try {
      const updated = await projectService.restore(params.projectId);
      setProject(updated);
      toast.success("Project restored");
      setRestoreOpen(false);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to restore project.",
      );
    }
  }

  async function deleteProject() {
    if (!project || deleteConfirmation !== project.name) {
      toast.error("Type the project name to confirm deletion.");
      return;
    }
    try {
      await projectService.remove(params.projectId, deleteConfirmation);
      toast.success("Project deleted");
      router.push("/projects");
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to delete project.",
      );
    }
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !project) {
    return (
      <ErrorState
        title="Settings unavailable"
        message={error ?? "This project is unavailable."}
        onRetry={() => void load()}
      />
    );
  }

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Button asChild variant="ghost" size="sm" className="-ml-2 w-fit">
          <Link href={`/projects/${project.id}`}>
            <ArrowLeft className="size-4" />
            Back to project
          </Link>
        </Button>
        <h1 className={typography.pageTitle}>Project settings</h1>
        <p className="text-sm text-muted">{project.name}</p>
      </div>

      <Tabs defaultValue="general">
        <TabsList>
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="repository">Repository</TabsTrigger>
          <TabsTrigger value="review">Review Settings</TabsTrigger>
          <TabsTrigger value="danger">Danger Zone</TabsTrigger>
        </TabsList>

        <TabsContent value="general">
          <Card>
            <CardHeader>
              <CardTitle>General</CardTitle>
            </CardHeader>
            <CardContent>
              <ProjectForm
                initial={project}
                submitting={saving}
                submitLabel="Save general settings"
                onSubmit={saveGeneral}
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="repository">
          <Card>
            <CardHeader>
              <CardTitle>Repository</CardTitle>
              <p className="text-xs text-muted">
                Provider connections (GitHub / Azure DevOps OAuth) arrive later.
                ZIP upload foundation is available from the API.
              </p>
            </CardHeader>
            <CardContent>
              <ProjectForm
                initial={project}
                submitting={saving}
                submitLabel="Save repository settings"
                onSubmit={saveGeneral}
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="review">
          <Card>
            <CardHeader>
              <CardTitle>Review settings</CardTitle>
              <p className="text-xs text-muted">
                Stored configuration only — categories are not executed until
                Phase 6.
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label className="normal-case tracking-normal text-sm">
                  Default review severity
                </Label>
                <Select
                  value={defaultSeverity}
                  onValueChange={(value) =>
                    setDefaultSeverity(value as FindingSeverity)
                  }
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="CRITICAL">Critical</SelectItem>
                    <SelectItem value="HIGH">High</SelectItem>
                    <SelectItem value="MEDIUM">Medium</SelectItem>
                    <SelectItem value="LOW">Low</SelectItem>
                    <SelectItem value="INFO">Info</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label className="normal-case tracking-normal text-sm">
                  Enabled review categories
                </Label>
                <div className="grid gap-2 sm:grid-cols-2">
                  {REVIEW_CATEGORIES.map((category) => {
                    const checked = categories.includes(category);
                    return (
                      <label
                        key={category}
                        className="flex items-center gap-2 rounded-md border border-border px-3 py-2 text-sm"
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => {
                            setCategories((current) =>
                              checked
                                ? current.filter((item) => item !== category)
                                : [...current, category],
                            );
                          }}
                        />
                        {category === "Bug"
                          ? "Bug Detection"
                          : category === "Quality"
                            ? "Code Quality"
                            : category}
                      </label>
                    );
                  })}
                </div>
              </div>
              <Button onClick={() => void saveReviewSettings()} disabled={saving}>
                {saving ? "Saving..." : "Save review settings"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="danger">
          <Card className="border-danger/40">
            <CardHeader>
              <CardTitle>Danger zone</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {project.status === "active" ? (
                <div className="flex flex-col gap-3 rounded-md border border-border p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-sm font-medium text-text">
                      Archive project
                    </p>
                    <p className="text-xs text-muted">
                      Archived projects are hidden from the active list but can
                      be restored later.
                    </p>
                  </div>
                  <Button variant="outline" onClick={() => setArchiveOpen(true)}>
                    Archive
                  </Button>
                </div>
              ) : (
                <div className="flex flex-col gap-3 rounded-md border border-border p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-sm font-medium text-text">
                      Restore project
                    </p>
                    <p className="text-xs text-muted">
                      Make this project active again.
                    </p>
                  </div>
                  <Button variant="outline" onClick={() => setRestoreOpen(true)}>
                    Restore
                  </Button>
                </div>
              )}

              <div className="flex flex-col gap-3 rounded-md border border-danger/40 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-medium text-text">
                    Delete project permanently
                  </p>
                  <p className="text-xs text-muted">
                    Deletes the project, reviews, findings, and activity. This
                    cannot be undone.
                  </p>
                </div>
                <Button variant="danger" onClick={() => setDeleteOpen(true)}>
                  Delete
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      <Modal
        open={archiveOpen}
        onOpenChange={setArchiveOpen}
        title="Archive this project?"
        description="Archived projects are hidden from active projects but can be restored later."
        confirmLabel="Archive project"
        onConfirm={() => void archiveProject()}
      />

      <Modal
        open={restoreOpen}
        onOpenChange={setRestoreOpen}
        title="Restore this project?"
        description="The project will return to the active list."
        confirmLabel="Restore project"
        onConfirm={() => void restoreProject()}
      />

      <Modal
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Permanently delete project?"
        description={`Type ${project.name} to confirm permanent deletion.`}
      >
        <div className="space-y-4">
          <div className="space-y-2">
            <Label
              htmlFor="delete-confirm"
              className="normal-case tracking-normal text-sm"
            >
              Project name
            </Label>
            <Input
              id="delete-confirm"
              value={deleteConfirmation}
              onChange={(event) => setDeleteConfirmation(event.target.value)}
              placeholder={project.name}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeleteOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              disabled={deleteConfirmation !== project.name}
              onClick={() => void deleteProject()}
            >
              Delete permanently
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
