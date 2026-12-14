import { FolderClosed, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { NameDialog, type Named } from "@/components/NameDialog";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { plural } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useAction, useCollections } from "@/lib/queries";
import type { Collection } from "@/lib/types";

export default function Collections() {
  useTitle("Collections");
  const navigate = useNavigate();
  const collections = useCollections();
  const [creating, setCreating] = useState(false);
  const create = useAction(
    async (values: Named) => (await api.post<Collection>("/collections", values)).data,
    {
      touches: ["collections", "dashboard"],
      onSuccess: (collection) => void navigate(`/collections/${collection.id}`),
    },
  );
  return (
    <>
      <PageHeader
        title="Collections"
        description="Group papers by topic, course or project. Search and questions can be limited to one collection."
        actions={
          <Button variant="primary" onClick={() => setCreating(true)}>
            <Plus aria-hidden className="size-4" /> New collection
          </Button>
        }
      />
      <Loaded query={collections}>
        {(items) =>
          items.length ? (
            <ul className="divide-y border-y">
              {items.map((c) => (
                <li
                  key={c.id}
                  className="relative flex items-center gap-4 px-2 py-4 hover:bg-card"
                >
                  <FolderClosed
                    aria-hidden
                    strokeWidth={1.5}
                    className="size-6 shrink-0 text-muted"
                  />
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/collections/${c.id}`}
                      className="font-semibold after:absolute after:inset-0"
                    >
                      {c.name}
                    </Link>
                    {c.description && (
                      <p className="truncate text-sm text-muted">{c.description}</p>
                    )}
                  </div>
                  <span className="shrink-0 text-sm text-muted">
                    {plural(c.paper_count, "paper")}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              icon={FolderClosed}
              title="No collections yet"
              action={
                <Button variant="primary" onClick={() => setCreating(true)}>
                  Create a collection
                </Button>
              }
            >
              A paper can be in several collections, and stays in your library when you
              remove it from one.
            </EmptyState>
          )
        }
      </Loaded>
      <NameDialog
        open={creating}
        onOpenChange={setCreating}
        title="New collection"
        action="Create collection"
        busy={create.isPending}
        onSave={create.mutate}
      />
    </>
  );
}
