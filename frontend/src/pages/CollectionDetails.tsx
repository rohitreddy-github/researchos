import {
  FileText,
  FolderMinus,
  MessagesSquare,
  Pencil,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { NameDialog, type Named } from "@/components/NameDialog";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { PaperRow } from "@/components/PaperRow";
import { Button, IconButton } from "@/components/ui/Button";
import { buttonClass } from "@/components/ui/buttonClass";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { PageHeader, Pagination } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { useTitle } from "@/lib/hooks";
import { useAction, useApi, usePapers } from "@/lib/queries";
import type { Collection } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const PAGE_SIZE = 24;
const TOUCHES = ["collections", "papers"];

export default function CollectionDetails() {
  const { id = "" } = useParams();
  const collection = useApi<Collection>(["collections", id], `/collections/${id}`);
  useTitle(collection.data?.name ?? "Collection");
  return (
    <Loaded query={collection}>{(data) => <Details key={id} collection={data} />}</Loaded>
  );
}

function Details({ collection }: { collection: Collection }) {
  const { id } = collection;
  const navigate = useNavigate();
  const [url, setUrl] = useUrlState();
  const offset = Number(url.offset ?? 0);
  const [editing, setEditing] = useState(false);
  const [adding, setAdding] = useState(false);
  const papers = usePapers({ collection_id: id, skip: offset, limit: PAGE_SIZE });

  const rename = useAction((values: Named) => api.patch(`/collections/${id}`, values), {
    touches: TOUCHES,
    onSuccess: () => setEditing(false),
  });
  const remove = useAction(() => api.delete(`/collections/${id}`), {
    touches: [...TOUCHES, "dashboard"],
    success: "Collection deleted",
    onSuccess: () => void navigate("/collections", { replace: true }),
  });
  const takeOut = useAction(
    (paperId: string) => api.delete(`/collections/${id}/papers/${paperId}`),
    { touches: TOUCHES, success: "Removed from the collection" },
  );

  return (
    <>
      <PageHeader
        title={collection.name}
        description={collection.description}
        actions={
          <>
            <Button variant="primary" onClick={() => setAdding(true)}>
              <Plus aria-hidden className="size-4" /> Add papers
            </Button>
            <Link to={`/search?collection_id=${id}`} className={buttonClass()}>
              <Search aria-hidden className="size-4" /> Search
            </Link>
            <Link to={`/chat?collection=${id}`} className={buttonClass()}>
              <MessagesSquare aria-hidden className="size-4" /> Ask
            </Link>
            <IconButton label="Edit collection" onClick={() => setEditing(true)}>
              <Pencil className="size-4" />
            </IconButton>
            <ConfirmButton
              title="Delete this collection?"
              description="The papers stay in your library."
              action="Delete collection"
              onConfirm={() => remove.mutate()}
              trigger={(open) => (
                <IconButton label="Delete collection" onClick={open}>
                  <Trash2 className="size-4" />
                </IconButton>
              )}
            />
          </>
        }
      />
      <Loaded query={papers}>
        {({ items, total }) =>
          items.length ? (
            <>
              <ul className="divide-y border-t">
                {items.map((paper) => (
                  <PaperRow
                    key={paper.id}
                    paper={paper}
                    menu={
                      <IconButton
                        label={`Remove ${paper.title} from this collection`}
                        onClick={() => takeOut.mutate(paper.id)}
                      >
                        <FolderMinus className="size-4" />
                      </IconButton>
                    }
                  />
                ))}
              </ul>
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                total={total}
                onChange={(next) =>
                  setUrl({ offset: next ? String(next) : null }, { replace: false })
                }
              />
            </>
          ) : (
            <EmptyState
              icon={FileText}
              title="No papers in this collection"
              action={
                <Button variant="primary" onClick={() => setAdding(true)}>
                  Add papers
                </Button>
              }
            >
              Choose papers from your library to add them here.
            </EmptyState>
          )
        }
      </Loaded>
      <NameDialog
        open={editing}
        onOpenChange={setEditing}
        title="Edit collection"
        action="Save changes"
        initial={collection}
        busy={rename.isPending}
        onSave={rename.mutate}
      />
      <Dialog
        open={adding}
        onOpenChange={setAdding}
        title={`Add papers to ${collection.name}`}
        className="max-w-xl"
      >
        <AddPapers id={id} onDone={() => setAdding(false)} />
      </Dialog>
    </>
  );
}

function AddPapers({ id, onDone }: { id: string; onDone: () => void }) {
  const [selected, setSelected] = useState<PickedPaper[]>([]);
  const add = useAction(
    () => api.post(`/collections/${id}/papers`, { paper_ids: selected.map((p) => p.id) }),
    { touches: TOUCHES, success: "Papers added", onSuccess: onDone },
  );
  return (
    <>
      <PaperPicker selected={selected} onChange={setSelected} max={100} />
      <div className="mt-4 flex justify-end gap-2">
        <Button onClick={onDone}>Cancel</Button>
        <Button
          variant="primary"
          busy={add.isPending}
          disabled={!selected.length}
          onClick={() => add.mutate()}
        >
          Add papers
        </Button>
      </div>
    </>
  );
}
