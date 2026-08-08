"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { GitHubBranchPicker } from "@/components/github/github-branch-picker";
import { GitHubConnectButton } from "@/components/github/github-connect-button";
import { GitHubRepositoryPicker } from "@/components/github/github-repository-picker";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { ApiError } from "@/lib/api/config";
import { githubService } from "@/services/github";
import type { GitHubConnection, GitHubRepository } from "@/types/github";

interface GitHubProjectWizardProps {
  connection: GitHubConnection | null;
  onCancel?: () => void;
  onNeedConnect?: () => void;
}

export function GitHubProjectWizard({
  connection,
  onCancel,
  onNeedConnect,
}: GitHubProjectWizardProps) {
  const router = useRouter();
  const [selected, setSelected] = useState<GitHubRepository | null>(null);
  const [branch, setBranch] = useState("main");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [connecting, setConnecting] = useState(false);

  async function connect() {
    setConnecting(true);
    try {
      const { authorize_url } = await githubService.connect();
      window.location.assign(authorize_url);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to start GitHub authorization.",
      );
      setConnecting(false);
      onNeedConnect?.();
    }
  }

  async function createProject() {
    if (!selected) {
      toast.error("Select a repository first.");
      return;
    }
    if (!name.trim()) {
      toast.error("Project name is required.");
      return;
    }
    setSubmitting(true);
    try {
      const project = await githubService.createProject({
        name: name.trim(),
        description: description.trim() || undefined,
        owner: selected.owner,
        repo: selected.name,
        default_branch: branch,
        primary_language: selected.language ?? undefined,
      });
      toast.success("GitHub project created.");
      router.push(`/projects/${project.id}`);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : "Unable to create GitHub project.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  if (!connection?.connected) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-muted">
          Connect GitHub to choose a repository without pasting a URL or token.
        </p>
        <GitHubConnectButton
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
    <div className="flex min-h-0 flex-1 flex-col gap-6 overflow-hidden">
      <div className="shrink-0">
        <p className="text-sm text-muted">
          Connected as @{connection.github_username}. Select a repository and
          branch.
        </p>
      </div>

      <GitHubRepositoryPicker
        selectedId={selected?.id}
        onSelect={(repo) => {
          setSelected(repo);
          setBranch(repo.default_branch);
          setName(repo.name);
          setDescription(repo.description ?? "");
        }}
      />

      {selected ? (
        <div className="shrink-0 space-y-4 rounded-lg border border-border bg-surface p-4">
          <div className="space-y-2">
            <Label htmlFor="gh-project-name" className="normal-case tracking-normal text-sm">
              Project name
            </Label>
            <Input
              id="gh-project-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label
              htmlFor="gh-project-description"
              className="normal-case tracking-normal text-sm"
            >
              Description
            </Label>
            <Textarea
              id="gh-project-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
            />
          </div>
          <GitHubBranchPicker
            owner={selected.owner}
            repo={selected.name}
            value={branch}
            onChange={(next) => setBranch(next)}
          />
          <p className="text-xs text-muted">
            Repository:{" "}
            <span className="font-mono text-text">{selected.full_name}</span>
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
