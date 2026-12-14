import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { plural } from "@/lib/format";
import { useAction, useCollections } from "@/lib/queries";
import type { Collection } from "@/lib/types";
import { Button } from "./ui/Button";
import { Dialog } from "./ui/Dialog";
import { Loaded, SkeletonList } from "./ui/Feedback";
import { Input } from "./ui/Form";

export function AddToCollection({
  paperIds,
  open,
  onOpenChange,
  onDone,
}: {
  paperIds: string[];
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onDone?: () => void;
}) {
  const collections = useCollections();
  const [name, setName] = useState("");
  const add = useAction(
    (id: string) => api.post(`/collections/${id}/papers`, { paper_ids: paperIds }),
    {
      touches: ["collections", "papers"],
      success: "Added to the collection",
      onSuccess: () => {
        onOpenChange(false);
        onDone?.();
      },
    },
  );
  const create = useAction(
    async () => (await api.post<Collection>("/collections", { name })).data,
    {
      touches: ["collections"],
      onSuccess: (collection) => {
        setName("");
        add.mutate(collection.id);
      },
    },
  );
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (name.trim()) create.mutate();
  };

  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="Add to a collection"
      description={`${plural(paperIds.length, "paper")} will be added.`}
    >
      <Loaded query={collections} skeleton={<SkeletonList rows={3} className="h-10" />}>
        {(items) =>
          items.length > 0 && (
            <ul className="mb-4 max-h-64 divide-y overflow-y-auto rounded-lg border">
              {items.map((collection) => (
                <li key={collection.id}>
                  <button
                    type="button"
                    disabled={add.isPending}
                    onClick={() => add.mutate(collection.id)}
                    className="flex w-full justify-between gap-3 px-3 py-2.5 text-left text-sm hover:bg-card"
                  >
                    <span className="truncate font-medium">{collection.name}</span>
                    <span className="shrink-0 text-muted">
                      {plural(collection.paper_count, "paper")}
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
          aria-label="Name of a new collection"
          placeholder="New collection"
          maxLength={255}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <Button type="submit" busy={create.isPending} disabled={!name.trim()}>
          Create and add
        </Button>
      </form>
    </Dialog>
  );
}
