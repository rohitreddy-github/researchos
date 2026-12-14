import { Columns3, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { Button, IconButton } from "@/components/ui/Button";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useAction, useApi } from "@/lib/queries";
import type { Comparison, ComparisonSummary } from "@/lib/types";

/** Papers that were selected in the library come with the navigation. */
function useChosenPapers(): PickedPaper[] {
  const state = useLocation().state as { papers?: PickedPaper[] } | null;
  return state?.papers ?? [];
}

const TOUCHES = ["comparisons", "dashboard"];

export default function Compare() {
  useTitle("Compare papers");
  const navigate = useNavigate();
  const chosen = useChosenPapers();
  const [open, setOpen] = useState(chosen.length > 0);
  const [papers, setPapers] = useState(chosen);
  const comparisons = useApi<ComparisonSummary[]>(["comparisons"], "/compare");
  const create = useAction(
    async () =>
      (await api.post<Comparison>("/compare", { paper_ids: papers.map((p) => p.id) })).data,
    { touches: TOUCHES, onSuccess: (c) => void navigate(`/compare/${c.id}`) },
  );
  const remove = useAction((id: string) => api.delete(`/compare/${id}`), {
    touches: TOUCHES,
  });

  return (
    <>
      <PageHeader
        title="Compare papers"
        description="Put two to six papers side by side: problem, method, data, results, limitations and more."
        actions={
          <Button variant="primary" onClick={() => setOpen(true)}>
            <Plus aria-hidden className="size-4" /> New comparison
          </Button>
        }
      />
      <Loaded query={comparisons}>
        {(items) =>
          items.length ? (
            <ul className="divide-y border-y">
              {items.map((item) => (
                <li key={item.id} className="flex items-start gap-3 py-4">
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/compare/${item.id}`}
                      className="font-semibold hover:text-primary-text"
                    >
                      {item.name ?? "Comparison"}
                    </Link>
                    {item.summary && (
                      <p className="mt-0.5 line-clamp-2 max-w-3xl text-sm text-muted">
                        {item.summary}
                      </p>
                    )}
                    <p className="mt-1 text-[13px] text-muted">
                      {timeAgo(item.created_at)}
                    </p>
                  </div>
                  <ConfirmButton
                    title="Delete this comparison?"
                    description="The papers stay in your library."
                    action="Delete comparison"
                    onConfirm={() => remove.mutate(item.id)}
                    trigger={(confirm) => (
                      <IconButton
                        label={`Delete ${item.name ?? "comparison"}`}
                        onClick={confirm}
                      >
                        <Trash2 className="size-4" />
                      </IconButton>
                    )}
                  />
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              icon={Columns3}
              title="No comparisons yet"
              action={
                <Button variant="primary" onClick={() => setOpen(true)}>
                  Choose papers
                </Button>
              }
            >
              Choose papers that work on the same problem to see where they differ.
            </EmptyState>
          )
        }
      </Loaded>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="Choose two to six papers"
        className="max-w-xl"
      >
        <PaperPicker selected={papers} onChange={setPapers} max={6} />
        <div className="mt-4 flex items-center justify-end gap-2">
          {create.isPending && (
            <span role="status" className="mr-auto text-sm text-muted">
              Reading the papers. This can take a minute.
            </span>
          )}
          <Button
            variant="primary"
            busy={create.isPending}
            disabled={papers.length < 2}
            onClick={() => create.mutate()}
          >
            Compare
          </Button>
        </div>
      </Dialog>
    </>
  );
}
