"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type {
  Project,
  ProjectCreateInput,
  RepositoryProvider,
} from "@/types/platform";

export interface ProjectFormValues {
  name: string;
  description: string;
  repository_url: string;
  repository_provider: RepositoryProvider;
  default_branch: string;
  primary_language: string;
}

const emptyValues: ProjectFormValues = {
  name: "",
  description: "",
  repository_url: "",
  repository_provider: "none",
  default_branch: "main",
  primary_language: "",
};

export function projectToFormValues(project?: Project | null): ProjectFormValues {
  if (!project) return emptyValues;
  return {
    name: project.name,
    description: project.description ?? "",
    repository_url: project.repository_url ?? "",
    repository_provider: project.repository_provider,
    default_branch: project.default_branch,
    primary_language: project.primary_language ?? "",
  };
}

export function formValuesToCreateInput(
  values: ProjectFormValues,
): ProjectCreateInput {
  return {
    name: values.name.trim(),
    description: values.description.trim() || undefined,
    repository_url: values.repository_url.trim() || undefined,
    repository_provider: values.repository_provider,
    default_branch: values.default_branch.trim() || "main",
    primary_language: values.primary_language.trim() || undefined,
  };
}

export interface ProjectFormProps {
  initial?: Project | null;
  submitting?: boolean;
  submitLabel?: string;
  onSubmit: (values: ProjectFormValues) => Promise<void> | void;
  onCancel?: () => void;
}

export function ProjectForm({
  initial,
  submitting = false,
  submitLabel = "Save project",
  onSubmit,
  onCancel,
}: ProjectFormProps) {
  const [values, setValues] = useState<ProjectFormValues>(() =>
    projectToFormValues(initial),
  );
  const [errors, setErrors] = useState<Partial<Record<keyof ProjectFormValues, string>>>(
    {},
  );
  const initialId = initial?.id ?? "new";

  useEffect(() => {
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) {
        setValues(projectToFormValues(initial));
        setErrors({});
      }
    });
    return () => {
      cancelled = true;
    };
  }, [initial, initialId]);

  function update<K extends keyof ProjectFormValues>(
    key: K,
    value: ProjectFormValues[K],
  ) {
    setValues((current) => ({ ...current, [key]: value }));
    setErrors((current) => ({ ...current, [key]: undefined }));
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const nextErrors: Partial<Record<keyof ProjectFormValues, string>> = {};
    if (!values.name.trim()) nextErrors.name = "Project name is required.";
    if (!values.default_branch.trim()) {
      nextErrors.default_branch = "Default branch is required.";
    }
    if (
      values.repository_url.trim() &&
      values.repository_url.includes("://") &&
      !values.repository_url.trim().toLowerCase().startsWith("https://")
    ) {
      nextErrors.repository_url = "Repository URL must use HTTPS.";
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;
    await onSubmit(values);
  }

  return (
    <form className="space-y-4" onSubmit={(event) => void handleSubmit(event)}>
      <div className="space-y-2">
        <Label htmlFor="project-name" className="normal-case tracking-normal text-sm">
          Project name
        </Label>
        <Input
          id="project-name"
          value={values.name}
          onChange={(event) => update("name", event.target.value)}
          aria-invalid={Boolean(errors.name)}
        />
        {errors.name ? <p className="text-xs text-danger">{errors.name}</p> : null}
      </div>

      <div className="space-y-2">
        <Label
          htmlFor="project-description"
          className="normal-case tracking-normal text-sm"
        >
          Description
        </Label>
        <Textarea
          id="project-description"
          value={values.description}
          onChange={(event) => update("description", event.target.value)}
        />
      </div>

      <div className="space-y-2">
        <Label className="normal-case tracking-normal text-sm">
          Repository provider
        </Label>
        <Select
          value={values.repository_provider}
          onValueChange={(value) =>
            update("repository_provider", value as RepositoryProvider)
          }
        >
          <SelectTrigger>
            <SelectValue placeholder="Select provider" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="none">None (connect later)</SelectItem>
            <SelectItem value="github">GitHub</SelectItem>
            <SelectItem value="azure_devops">
              Azure DevOps (coming soon)
            </SelectItem>
            <SelectItem value="upload">ZIP Upload</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted">
          Prefer{" "}
          <span className="text-text">Create Project → GitHub</span> to select a
          repository after connecting your account. Manual GitHub URLs are
          optional.
        </p>
      </div>

      <div className="space-y-2">
        <Label htmlFor="project-repo" className="normal-case tracking-normal text-sm">
          Repository URL
        </Label>
        <Input
          id="project-repo"
          placeholder="https://github.com/org/repo"
          value={values.repository_url}
          onChange={(event) => update("repository_url", event.target.value)}
          aria-invalid={Boolean(errors.repository_url)}
        />
        {errors.repository_url ? (
          <p className="text-xs text-danger">{errors.repository_url}</p>
        ) : null}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label
            htmlFor="project-branch"
            className="normal-case tracking-normal text-sm"
          >
            Default branch
          </Label>
          <Input
            id="project-branch"
            value={values.default_branch}
            onChange={(event) => update("default_branch", event.target.value)}
            aria-invalid={Boolean(errors.default_branch)}
          />
          {errors.default_branch ? (
            <p className="text-xs text-danger">{errors.default_branch}</p>
          ) : null}
        </div>
        <div className="space-y-2">
          <Label
            htmlFor="project-language"
            className="normal-case tracking-normal text-sm"
          >
            Primary language
          </Label>
          <Input
            id="project-language"
            placeholder="TypeScript"
            value={values.primary_language}
            onChange={(event) => update("primary_language", event.target.value)}
          />
        </div>
      </div>

      <div className="flex justify-end gap-2 pt-2">
        {onCancel ? (
          <Button type="button" variant="outline" onClick={onCancel}>
            Cancel
          </Button>
        ) : null}
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : submitLabel}
        </Button>
      </div>
    </form>
  );
}
