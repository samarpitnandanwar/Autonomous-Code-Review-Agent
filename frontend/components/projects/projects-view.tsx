"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { FolderGit2, Plus, Search } from "lucide-react";

import { ProjectCard } from "@/components/projects/project-card";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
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
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { projectService } from "@/services/projects";
import type { Project, RepositoryProvider } from "@/types/platform";

export function ProjectsView() {
  const router = useRouter();
  const { isAuthenticated, isInitialized } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [repositoryUrl, setRepositoryUrl] = useState("");
  const [provider, setProvider] = useState<RepositoryProvider>("github");
  const [branch, setBranch] = useState("main");
  const [language, setLanguage] = useState("");

  async function load(nextSearch = search) {
    setLoading(true);
    setError(null);
    try {
      const result = await projectService.list({
        search: nextSearch || undefined,
        page: 1,
        page_size: 50,
      });
      setProjects(result.items);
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
      if (!cancelled) void load();
    });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated]);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    try {
      const project = await projectService.create({
        name,
        description: description || undefined,
        repository_url: repositoryUrl || undefined,
        repository_provider: provider,
        default_branch: branch || "main",
        primary_language: language || undefined,
      });
      toast.success("Project created");
      setModalOpen(false);
      setName("");
      setDescription("");
      setRepositoryUrl("");
      setLanguage("");
      setProvider("github");
      setBranch("main");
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
            Connected repositories and uploaded workspaces.
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="size-4" />
          Create Project
        </Button>
      </div>

      <form
        className="flex max-w-md gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          void load(search);
        }}
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
          <Input
            className="pl-9"
            placeholder="Search projects…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <Button type="submit" variant="outline">
          Search
        </Button>
      </form>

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
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {projects.map((project) => (
            <ProjectCard
              key={project.id}
              project={project}
              href={`/projects/${project.id}`}
            />
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        onOpenChange={setModalOpen}
        title="Create project"
        description="Providers can be connected in later phases. You can still create the project record now."
      >
        <form className="space-y-4" onSubmit={onCreate}>
          <div className="space-y-2">
            <Label htmlFor="name" className="normal-case tracking-normal text-sm">
              Project name
            </Label>
            <Input
              id="name"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="description" className="normal-case tracking-normal text-sm">
              Description
            </Label>
            <Textarea
              id="description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label className="normal-case tracking-normal text-sm">Provider</Label>
            <Select
              value={provider}
              onValueChange={(value) => setProvider(value as RepositoryProvider)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select provider" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="github">GitHub (coming soon)</SelectItem>
                <SelectItem value="azure_devops">
                  Azure DevOps (coming soon)
                </SelectItem>
                <SelectItem value="upload">ZIP Upload (coming soon)</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="repo" className="normal-case tracking-normal text-sm">
              Repository URL
            </Label>
            <Input
              id="repo"
              placeholder="github.com/org/repo"
              value={repositoryUrl}
              onChange={(event) => setRepositoryUrl(event.target.value)}
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="branch" className="normal-case tracking-normal text-sm">
                Default branch
              </Label>
              <Input
                id="branch"
                value={branch}
                onChange={(event) => setBranch(event.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="language" className="normal-case tracking-normal text-sm">
                Primary language
              </Label>
              <Input
                id="language"
                placeholder="TypeScript"
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setModalOpen(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create project"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
