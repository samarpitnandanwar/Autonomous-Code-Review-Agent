import { EmptyState } from "@/components/ui/empty-state";
import { ProjectCard } from "@/components/projects/project-card";
import { mockProjects } from "@/lib/mock-data";
import { typography } from "@/lib/constants/design-tokens";

export const metadata = { title: "Projects" };

export default function ProjectsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className={typography.pageTitle}>Projects</h1>
        <p className="mt-1 text-sm text-muted">
          Connected repositories and uploaded workspaces.
        </p>
      </div>
      {mockProjects.length === 0 ? (
        <EmptyState
          title="No projects yet"
          description="Create a project to start reviewing code."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {mockProjects.map((project) => (
            <ProjectCard key={project.id} project={project} />
          ))}
        </div>
      )}
    </div>
  );
}
