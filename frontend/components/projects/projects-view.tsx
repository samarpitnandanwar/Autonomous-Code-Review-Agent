"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { FolderGit2, Cloud, Plus, Search } from "lucide-react";

import { AzureDevOpsProjectWizard } from "@/components/azure-devops/azure-project-wizard";
import { GitHubProjectWizard } from "@/components/github/github-project-wizard";
import {
  ProjectForm,
  formValuesToCreateInput,
  type ProjectFormValues,
} from "@/components/projects/project-form";
import { ProjectCard } from "@/components/projects/project-card";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorState } from "@/components/ui/error-state";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { azureDevOpsService } from "@/services/azure-devops";
import { githubService } from "@/services/github";
import { projectService } from "@/services/projects";
import type { AzureDevOpsConnection } from "@/types/azure-devops";
import type { GitHubConnection } from "@/types/github";
import type { Project } from "@/types/platform";

export function ProjectsView() {
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("active");
  const [provider, setProvider] = useState("all");
  const [language, setLanguage] = useState("");
  const [sortBy, setSortBy] = useState("updated_at");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [connection, setConnection] = useState<GitHubConnection | null>(null);
  const [azureConnection, setAzureConnection] =
    useState<AzureDevOpsConnection | null>(null);

  async function load(overrides?: {
    search?: string;
    status?: string;
    provider?: string;
    language?: string;
    sort_by?: string;
    page?: number;
  }) {
    setLoading(true);
    setError(null);
    try {
      const nextPage = overrides?.page ?? page;
      const result = await projectService.list({
        search: (overrides?.search ?? search) || undefined,
        status: overrides?.status ?? status,
        provider:
          (overrides?.provider ?? provider) === "all"
            ? undefined
            : (overrides?.provider ?? provider),
        language: (overrides?.language ?? language) || undefined,
        sort_by: overrides?.sort_by ?? sortBy,
        sort_dir: "desc",
        page: nextPage,
        page_size: 12,
      });
      setProjects(result.items);
      setTotalPages(result.total_pages);
      setPage(result.page);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load projects. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) void load({ page: 1 });
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated, status, provider, sortBy]);

  useEffect(() => {
    if (!(isInitialized && isAuthenticated && modalOpen)) return;
    let cancelled = false;
    void Promise.all([
      githubService.getConnection().catch(() => null),
      azureDevOpsService.getConnection().catch(() => null),
    ]).then(([github, azure]) => {
      if (cancelled) return;
      setConnection(github);
      setAzureConnection(azure);
    });
    return () => {
      cancelled = true;
    };
  }, [isInitialized, isAuthenticated, modalOpen]);

  async function onCreate(values: ProjectFormValues) {
    setSubmitting(true);
    try {
      const project = await projectService.create(formValuesToCreateInput(values));
      toast.success("Project created");
      setModalOpen(false);
      router.push(`/projects/${project.id}`);
    } catch (err) {
      toast.error(
        err instanceof ApiError ? err.message : "Unable to create project.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className={typography.pageTitle}>Projects</h1>
          <p className="mt-1 text-sm text-muted">
            Manage workspaces, repository settings, and review readiness.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="size-4" />
          Create Project
        </Button>
      </div>

      <div className="grid gap-3 lg:grid-cols-[1fr_auto_auto_auto_auto]">
        <form
          className="flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void load({ search, page: 1 });
          }}
        >
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
            <Input
              className="pl-9"
              placeholder="Search name or repository URL…"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>
          <Button type="submit" variant="outline">
            Search
          </Button>
        </form>
        <Select value={status} onValueChange={setStatus}>
          <SelectTrigger className="w-[140px]">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="active">Active</SelectItem>
            <SelectItem value="archived">Archived</SelectItem>
          </SelectContent>
        </Select>
        <Select value={provider} onValueChange={setProvider}>
          <SelectTrigger className="w-[160px]">
            <SelectValue placeholder="Provider" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All providers</SelectItem>
            <SelectItem value="none">None</SelectItem>
            <SelectItem value="github">GitHub</SelectItem>
            <SelectItem value="azure_devops">Azure DevOps</SelectItem>
            <SelectItem value="upload">Upload</SelectItem>
          </SelectContent>
        </Select>
        <Input
          className="w-[140px]"
          placeholder="Language"
          value={language}
          onChange={(event) => setLanguage(event.target.value)}
          onBlur={() => void load({ language, page: 1 })}
        />
        <Select value={sortBy} onValueChange={setSortBy}>
          <SelectTrigger className="w-[160px]">
            <SelectValue placeholder="Sort" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="updated_at">Updated</SelectItem>
            <SelectItem value="created_at">Created</SelectItem>
            <SelectItem value="name">Name</SelectItem>
            <SelectItem value="last_review_at">Last review</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <ProjectCard key={index} loading />
          ))}
        </div>
      ) : projects.length === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No projects yet"
          description="Create your first project to start reviewing code."
          actionLabel="Create project"
          onAction={() => setModalOpen(true)}
        />
      ) : (
        <>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                href={`/projects/${project.id}`}
              />
            ))}
          </div>
          {totalPages > 1 ? (
            <div className="flex items-center justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => void load({ page: page - 1 })}
              >
                Previous
              </Button>
              <span className="text-xs text-muted">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => void load({ page: page + 1 })}
              >
                Next
              </Button>
            </div>
          ) : null}
        </>
      )}

      <Modal
        open={modalOpen}
        onOpenChange={setModalOpen}
        title="Create project"
        description="Use GitHub to pick a repository, or create a manual/ZIP project."
        contentClassName="flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden"
      >
        <Tabs defaultValue="github" className="flex min-h-0 flex-1 flex-col overflow-hidden">
          <TabsList className="shrink-0">
            <TabsTrigger value="github">
              <FolderGit2 className="size-4" />
              GitHub
            </TabsTrigger>
            <TabsTrigger value="azure">
              <Cloud className="size-4" />
              Azure DevOps
            </TabsTrigger>
            <TabsTrigger value="manual">Manual / ZIP</TabsTrigger>
          </TabsList>
          <TabsContent
            value="github"
            className="mt-4 flex min-h-0 flex-1 flex-col overflow-hidden data-[state=inactive]:hidden"
          >
            <GitHubProjectWizard
              connection={connection}
              onCancel={() => setModalOpen(false)}
            />
          </TabsContent>
          <TabsContent
            value="azure"
            className="mt-4 flex min-h-0 flex-1 flex-col overflow-y-auto data-[state=inactive]:hidden"
          >
            <AzureDevOpsProjectWizard
              connection={azureConnection}
              onCancel={() => setModalOpen(false)}
            />
          </TabsContent>
          <TabsContent
            value="manual"
            className="mt-4 flex min-h-0 flex-1 flex-col overflow-y-auto data-[state=inactive]:hidden"
          >
            <ProjectForm
              submitting={submitting}
              submitLabel="Create project"
              onCancel={() => setModalOpen(false)}
              onSubmit={onCreate}
            />
          </TabsContent>
        </Tabs>
      </Modal>
    </div>
  );
}
