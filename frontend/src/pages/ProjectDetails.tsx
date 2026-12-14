import { Archive, ArchiveRestore, MoreHorizontal, Pencil, Trash2, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { NameDialog, type Named } from "@/components/NameDialog";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { Button, IconButton } from "@/components/ui/Button";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Checkbox, Input } from "@/components/ui/Form";
import { Badge, PageHeader } from "@/components/ui/Layout";
import { Menu, MenuItem, MenuSeparator } from "@/components/ui/Menu";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { useTitle } from "@/lib/hooks";
import { useAction, useApi } from "@/lib/queries";
import type { ItemType, Note, Project } from "@/lib/types";

const KINDS: [ItemType, string, string][] = [
  ["paper", "Papers", "/papers/"],
  ["note", "Notes", "/workspace/notes/"],
  ["review", "Literature reviews", "/reviews/"],
  ["gap", "Research gaps", "/intelligence/gaps/"],
  ["question", "Research questions", "/intelligence/gaps/"],
  ["comparison", "Comparisons", "/compare/"],
  ["chat", "Conversations", "/chat/"],
];
const TOUCHES = ["projects"];

export default function ProjectDetails() {
  const { id = "" } = useParams();
  const project = useApi<Project>(["projects", id], `/projects/${id}`);
  useTitle(project.data?.title ?? "Project");
  return (
    <Loaded query={project} skeleton={<SkeletonList rows={4} />}>
      {(data) => <Details project={data} />}
    </Loaded>
  );
}

function Details({ project }: { project: Project }) {
  const navigate = useNavigate();
  const path = `/projects/${project.id}`;
  const archived = project.status === "archived";
  const [editing, setEditing] = useState(false);
  const [adding, setAdding] = useState(false);
  const update = useAction((changes: object) => api.patch(path, changes), {
    touches: TOUCHES,
    onSuccess: () => setEditing(false),
  });
  const remove = useAction(() => api.delete(path), {
    touches: [...TOUCHES, "dashboard"],
    success: "Project deleted",
    onSuccess: () => void navigate("/workspace", { replace: true }),
  });
  const detach = useAction((item: string) => api.delete(`${path}/items/${item}`), {
    touches: TOUCHES,
  });
  const addNote = useAction(
    async () => {
      const { data } = await api.post<Note>("/notes", { title: "Untitled note" });
      await api.post(`${path}/items`, { item_type: "note", item_id: data.id });
      return data;
    },
    {
      touches: [...TOUCHES, "notes"],
      onSuccess: (note) => void navigate(`/workspace/notes/${note.id}`),
    },
  );

  return (
    <>
      <PageHeader
        title={
          <span className="inline-flex flex-wrap items-center gap-2">
            {project.title}
            {archived && <Badge>Archived</Badge>}
          </span>
        }
        description={project.description}
        actions={
          <>
            <Button variant="primary" onClick={() => setAdding(true)}>
              Add papers
            </Button>
            <Button busy={addNote.isPending} onClick={() => addNote.mutate()}>
              New note
            </Button>
            <ConfirmButton
              title="Delete this project?"
              description="Its task list will be deleted. Papers, notes and everything else in it are kept."
              action="Delete project"
              onConfirm={() => remove.mutate()}
              trigger={(confirm) => (
                <Menu
                  trigger={
                    <IconButton label="More actions">
                      <MoreHorizontal className="size-4" />
                    </IconButton>
                  }
                >
                  <MenuItem onSelect={() => setEditing(true)}>
                    <Pencil /> Edit name and description
                  </MenuItem>
                  <MenuItem
                    onSelect={() =>
                      update.mutate({ status: archived ? "active" : "archived" })
                    }
                  >
                    {archived ? <ArchiveRestore /> : <Archive />}
                    {archived ? "Make active again" : "Archive"}
                  </MenuItem>
                  <MenuSeparator />
                  <MenuItem danger onSelect={confirm}>
                    <Trash2 /> Delete
                  </MenuItem>
                </Menu>
              )}
            />
          </>
        }
      />
      <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="order-2 space-y-8 lg:order-1">
          {project.items.length === 0 && (
            <p className="max-w-xl text-muted">
              Nothing here yet. Add papers, or use "Add to project" on a review, a research
              gap, a comparison or a conversation.
            </p>
          )}
          {KINDS.map(([kind, name, base]) => {
            const items = project.items.filter((item) => item.item_type === kind);
            if (!items.length) return null;
            return (
              <section key={kind}>
                <h2 className="mb-1 text-lg">{name}</h2>
                <ul className="divide-y">
                  {items.map((item) => (
                    <li key={item.id} className="flex items-center gap-2 py-2">
                      <Link
                        to={base + item.link_id}
                        className="min-w-0 flex-1 font-medium hover:text-primary-text"
                      >
                        {item.title}
                      </Link>
                      <IconButton
                        label={`Remove ${item.title} from the project`}
                        className="size-8"
                        onClick={() => detach.mutate(item.id)}
                      >
                        <X className="size-4" />
                      </IconButton>
                    </li>
                  ))}
                </ul>
              </section>
            );
          })}
        </div>
        <Tasks project={project} />
      </div>
      <NameDialog
        open={editing}
        onOpenChange={setEditing}
        title="Edit project"
        action="Save changes"
        initial={{ name: project.title, description: project.description }}
        busy={update.isPending}
        onSave={({ name, description }: Named) =>
          update.mutate({ title: name, description })
        }
      />
      <Dialog
        open={adding}
        onOpenChange={setAdding}
        title="Add papers"
        className="max-w-xl"
      >
        <AddPapers path={path} onDone={() => setAdding(false)} />
      </Dialog>
    </>
  );
}

function AddPapers({ path, onDone }: { path: string; onDone: () => void }) {
  const [papers, setPapers] = useState<PickedPaper[]>([]);
  const add = useAction(
    async () => {
      for (const paper of papers) {
        await api.post(`${path}/items`, { item_type: "paper", item_id: paper.id });
      }
    },
    { touches: TOUCHES, onSuccess: onDone },
  );
  return (
    <>
      <PaperPicker selected={papers} onChange={setPapers} max={50} />
      <div className="mt-4 flex justify-end">
        <Button
          variant="primary"
          busy={add.isPending}
          disabled={!papers.length}
          onClick={() => add.mutate()}
        >
          Add papers
        </Button>
      </div>
    </>
  );
}

function Tasks({ project }: { project: Project }) {
  const path = `/projects/${project.id}/tasks`;
  const [title, setTitle] = useState("");
  const add = useAction(() => api.post(path, { title: title.trim() }), {
    touches: TOUCHES,
    onSuccess: () => setTitle(""),
  });
  const toggle = useAction(
    ({ id, done }: { id: string; done: boolean }) => api.patch(`${path}/${id}`, { done }),
    { touches: TOUCHES },
  );
  const remove = useAction((id: string) => api.delete(`${path}/${id}`), {
    touches: TOUCHES,
  });
  return (
    <section className="order-1 self-start rounded-xl bg-card p-5 lg:order-2">
      <h2 className="mb-3 text-[15px]">Tasks</h2>
      <ul className="space-y-1.5">
        {project.tasks.map((task) => (
          <li key={task.id} className="flex items-start gap-1">
            <Checkbox
              className="flex-1 text-sm [&_input]:mt-0.5"
              checked={task.done}
              onChange={(e) => toggle.mutate({ id: task.id, done: e.target.checked })}
              label={
                <span className={cn(task.done && "text-muted line-through")}>
                  {task.title}
                </span>
              }
            />
            <IconButton
              label={`Delete task ${task.title}`}
              className="-my-1 size-7"
              onClick={() => remove.mutate(task.id)}
            >
              <X className="size-3.5" />
            </IconButton>
          </li>
        ))}
      </ul>
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          if (title.trim()) add.mutate();
        }}
      >
        <Input
          aria-label="New task"
          placeholder="New task"
          maxLength={500}
          className="h-9 text-sm"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <Button type="submit" className="h-9" busy={add.isPending} disabled={!title.trim()}>
          Add
        </Button>
      </form>
    </section>
  );
}
