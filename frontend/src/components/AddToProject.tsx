import { FolderKanban } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { plural } from "@/lib/format";
import { useAction, useProjects } from "@/lib/queries";
import type { ItemType, Project } from "@/lib/types";
import { Button } from "./ui/Button";
import { Dialog } from "./ui/Dialog";
import { Loaded, SkeletonList } from "./ui/Feedback";
import { Input } from "./ui/Form";

/** Saves a paper, note, review, gap, question, chat or comparison to a project. */
export function AddToProject({
  type,
  id,
  size = "sm",
  label = "Add to project",
}: {
  type: ItemType;
  id: string;
  size?: "sm" | "md";
  label?: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button size={size} onClick={() => setOpen(true)}>
        <FolderKanban aria-hidden className="size-4" /> {label}
      </Button>
      <Dialog open={open} onOpenChange={setOpen} title="Add to a project">
        <ProjectChoice type={type} id={id} onDone={() => setOpen(false)} />
      </Dialog>
    </>
  );
}

function ProjectChoice({
  type,
  id,
  onDone,
}: {
  type: ItemType;
  id: string;
  onDone: () => void;
}) {
  const projects = useProjects();
  const [title, setTitle] = useState("");
  const attach = useAction(
    (projectId: string) =>
      api.post(`/projects/${projectId}/items`, { item_type: type, item_id: id }),
    { touches: ["projects"], success: "Added to the project", onSuccess: onDone },
  );
  const create = useAction(
    async () => (await api.post<Project>("/projects", { title })).data,
    { touches: ["projects"], onSuccess: (project) => attach.mutate(project.id) },
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (title.trim()) create.mutate();
  };
  return (
    <>
      <Loaded query={projects} skeleton={<SkeletonList rows={3} className="h-10" />}>
        {(items) =>
          items.length > 0 && (
            <ul className="mb-4 max-h-64 divide-y overflow-y-auto rounded-lg border">
              {items
                .filter((p) => p.status === "active")
                .map((project) => (
                  <li key={project.id}>
                    <button
                      type="button"
                      disabled={attach.isPending}
                      onClick={() => attach.mutate(project.id)}
                      className="flex w-full justify-between gap-3 px-3 py-2.5 text-left text-sm hover:bg-card"
                    >
                      <span className="truncate font-medium">{project.title}</span>
                      <span className="shrink-0 text-muted">
                        {plural(project.item_count, "item")}
                      </span>
                    </button>
                  </li>
                ))}
            </ul>
          )
        }
      </Loaded>
      <form onSubmit={submit} className="flex gap-2">
        <Input
          aria-label="Name of a new project"
          placeholder="New project"
          maxLength={255}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <Button type="submit" busy={create.isPending} disabled={!title.trim()}>
          Create and add
        </Button>
      </form>
    </>
  );
}
