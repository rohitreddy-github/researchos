import { FolderKanban, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { NameDialog, type Named } from "@/components/NameDialog";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { Badge, Progress } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { plural } from "@/lib/format";
import { useAction, useProjects } from "@/lib/queries";
import type { Project } from "@/lib/types";

export function ProjectsTab() {
  const navigate = useNavigate();
  const projects = useProjects();
  const [creating, setCreating] = useState(false);
  const create = useAction(
    async ({ name, description }: Named) =>
      (await api.post<Project>("/projects", { title: name, description })).data,
    {
      touches: ["projects", "dashboard"],
      onSuccess: (project) => void navigate(`/workspace/projects/${project.id}`),
    },
  );
  return (
    <>
      <Loaded query={projects}>
        {(items) =>
          items.length ? (
            <>
              <div className="mb-3 flex justify-end">
                <Button variant="primary" onClick={() => setCreating(true)}>
                  <Plus aria-hidden className="size-4" /> New project
                </Button>
              </div>
              <ul className="grid gap-4 sm:grid-cols-2">
                {items.map((project) => (
                  <li
                    key={project.id}
                    className="relative rounded-xl border p-5 hover:bg-card"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <Link
                        to={`/workspace/projects/${project.id}`}
                        className="font-semibold after:absolute after:inset-0"
                      >
                        {project.title}
                      </Link>
                      {project.status === "archived" && <Badge>Archived</Badge>}
                    </div>
                    {project.description && (
                      <p className="mt-1 line-clamp-2 text-sm text-muted">
                        {project.description}
                      </p>
                    )}
                    <p className="mt-3 text-sm text-muted">
                      {plural(project.item_count, "item")}
                      {project.task_count > 0 &&
                        `, ${project.tasks_done} of ${plural(project.task_count, "task")} done`}
                    </p>
                    {project.task_count > 0 && (
                      <div className="mt-2">
                        <Progress
                          label={`Tasks done in ${project.title}`}
                          value={Math.round(
                            (100 * project.tasks_done) / project.task_count,
                          )}
                        />
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <EmptyState
              icon={FolderKanban}
              title="No projects yet"
              action={
                <Button variant="primary" onClick={() => setCreating(true)}>
                  Create a project
                </Button>
              }
            >
              A project keeps the papers, notes, conversations, reviews and research
              questions of one piece of work together, with a task list.
            </EmptyState>
          )
        }
      </Loaded>
      <NameDialog
        open={creating}
        onOpenChange={setCreating}
        title="New project"
        action="Create project"
        busy={create.isPending}
        onSave={create.mutate}
      />
    </>
  );
}
