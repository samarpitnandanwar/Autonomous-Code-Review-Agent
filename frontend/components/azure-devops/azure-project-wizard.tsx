"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { AzureBranchPicker } from "@/components/azure-devops/azure-branch-picker";
import { AzureDevOpsConnectButton } from "@/components/azure-devops/azure-connect-button";
import { AzureOrganizationPicker } from "@/components/azure-devops/azure-organization-picker";
import { AzureProjectPicker } from "@/components/azure-devops/azure-project-picker";
import { AzureRepositoryPicker } from "@/components/azure-devops/azure-repository-picker";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { ApiError } from "@/lib/api/config";
import { azureDevOpsService } from "@/services/azure-devops";
import type {
  AzureDevOpsConnection,
  AzureProject,
  AzureRepository,
} from "@/types/azure-devops";

interface AzureDevOpsProjectWizardProps {
  connection: AzureDevOpsConnection | null;
  onCancel?: () => void;
}

export function AzureDevOpsProjectWizard({
  connection,
  onCancel,
}: AzureDevOpsProjectWizardProps) {
  const router = useRouter();
  const [organization, setOrganization] = useState(
    connection?.organization ?? "",
  );
  const [azureProject, setAzureProject] = useState<AzureProject | null>(null);
  const [repository, setRepository] = useState<AzureRepository | null>(null);
  const [branch, setBranch] = useState("main");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [connecting, setConnecting] = useState(false);

  async function connect() {
    setConnecting(true);
    try {
      const { authorize_url } = await azureDevOpsService.connect();
      window.location.assign(authorize_url);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to start Azure DevOps authorization.",
      );
      setConnecting(false);
    }
  }

  async function createProject() {
    if (!organization || !azureProject || !repository) {
      toast.error("Select organization, project, and repository first.");
      return;
    }
    if (!name.trim()) {
      toast.error("Project name is required.");
      return;
    }
    setSubmitting(true);
    try {
      const project = await azureDevOpsService.createProject({
        name: name.trim(),
        description: description.trim() || undefined,
        organization,
        azure_project: azureProject.name,
        repository_id: repository.id,
        default_branch: branch,
      });
      toast.success("Azure DevOps project created.");
      router.push(`/projects/${project.id}`);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to create Azure DevOps project.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (!connection?.connected) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-muted">
          Connect Azure DevOps to choose an organization, project, and
          repository without pasting tokens.
        </p>
        <AzureDevOpsConnectButton
          onClick={() => void connect()}
          loading={connecting}
          disabled={connection ? !connection.configured : true}
        />
        {onCancel ? (
          <Button type="button" variant="outline" onClick={onCancel}>
            Cancel
          </Button>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <p className="text-sm text-muted">
        Connected as {connection.display_name}. Select organization → project →
        repository → branch.
      </p>

      <AzureOrganizationPicker
        value={organization}
        onChange={(next) => {
          setOrganization(next);
          setAzureProject(null);
          setRepository(null);
        }}
      />

      {organization ? (
        <AzureProjectPicker
          organization={organization}
          selectedId={azureProject?.id}
          onSelect={(project) => {
            setAzureProject(project);
            setRepository(null);
            setDescription(project.description ?? "");
          }}
        />
      ) : null}

      {organization && azureProject ? (
        <AzureRepositoryPicker
          organization={organization}
          project={azureProject.name}
          selectedId={repository?.id}
          onSelect={(repo) => {
            setRepository(repo);
            setBranch(repo.default_branch);
            setName(repo.name);
          }}
        />
      ) : null}

      {organization && azureProject && repository ? (
        <div className="space-y-4 rounded-lg border border-border bg-surface p-4">
          <div className="space-y-2">
            <Label
              htmlFor="ado-project-name"
              className="normal-case tracking-normal text-sm"
            >
              Project name
            </Label>
            <Input
              id="ado-project-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label
              htmlFor="ado-project-description"
              className="normal-case tracking-normal text-sm"
            >
              Description
            </Label>
            <Textarea
              id="ado-project-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </div>
          <AzureBranchPicker
            organization={organization}
            project={azureProject.name}
            repositoryId={repository.id}
            value={branch}
            onChange={(next) => setBranch(next)}
          />
          <p className="text-xs text-muted">
            {organization} / {azureProject.name} /{" "}
            <span className="font-mono text-text">{repository.name}</span>
          </p>
          <div className="flex justify-end gap-2">
            {onCancel ? (
              <Button type="button" variant="outline" onClick={onCancel}>
                Cancel
              </Button>
            ) : null}
            <Button
              type="button"
              disabled={submitting}
              onClick={() => void createProject()}
            >
              {submitting ? "Creating…" : "Create project"}
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
