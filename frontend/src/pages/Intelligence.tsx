import { Lightbulb, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { RunStatusBadge } from "@/components/Status";
import { Button, IconButton } from "@/components/ui/Button";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { Field, Input, Select } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { isRunning, useAction, useApi, useCollections } from "@/lib/queries";
import type { GapReportSummary } from "@/lib/types";

const TOUCHES = ["gap-reports", "dashboard"];

export default function Intelligence() {
  useTitle("Research intelligence");
  const [open, setOpen] = useState(false);
  const reports = useApi<GapReportSummary[]>(["gap-reports"], "/research-gap", {
    refetchInterval: (items) => (items?.some((r) => isRunning(r.status)) ? 3000 : false),
  });
  const remove = useAction((id: string) => api.delete(`/research-gap/${id}`), {
    touches: TOUCHES,
  });
  return (
    <>
      <PageHeader
        title="Research intelligence"
        description="Looks across your papers for trends, contradictions, repeated limitations and combinations nobody has tried."
        actions={
          <Button variant="primary" onClick={() => setOpen(true)}>
            <Plus aria-hidden className="size-4" /> New analysis
          </Button>
        }
      />
      <Loaded query={reports}>
        {(items) =>
          items.length ? (
            <ul className="divide-y border-y">
              {items.map((report) => (
                <li key={report.id} className="flex items-start gap-3 py-4">
                  <div className="min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/intelligence/${report.id}`}
                        className="font-semibold hover:text-primary-text"
                      >
                        {report.title}
                      </Link>
                      <RunStatusBadge status={report.status} />
                    </span>
                    <p className="mt-0.5 text-sm text-muted">
                      {report.stage ?? timeAgo(report.created_at)}
                    </p>
                  </div>
                  <ConfirmButton
                    title="Delete this analysis?"
                    description="Its research gaps and questions will be deleted too. This cannot be undone."
                    action="Delete analysis"
                    onConfirm={() => remove.mutate(report.id)}
                    trigger={(confirm) => (
                      <IconButton label={`Delete ${report.title}`} onClick={confirm}>
                        <Trash2 className="size-4" />
                      </IconButton>
                    )}
                  />
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              icon={Lightbulb}
              title="No analyses yet"
              action={
                <Button variant="primary" onClick={() => setOpen(true)}>
                  Analyse my papers
                </Button>
              }
            >
              Every gap comes with the sentences it is based on and research questions to
              start from. Five or more papers on one subject work best.
            </EmptyState>
          )
        }
      </Loaded>
      <Dialog open={open} onOpenChange={setOpen} title="New analysis" className="max-w-xl">
        <NewAnalysis />
      </Dialog>
    </>
  );
}

function NewAnalysis() {
  const navigate = useNavigate();
  const collections = useCollections();
  const [title, setTitle] = useState("");
  const [scope, setScope] = useState("");
  const [papers, setPapers] = useState<PickedPaper[]>([]);
  const chosen = scope === "chosen";
  const start = useAction(
    async () =>
      (
        await api.post<GapReportSummary>("/research-gap/analyze", {
          title: title.trim() || null,
          paper_ids: chosen ? papers.map((p) => p.id) : null,
          filters: scope && !chosen ? { collection_id: scope } : {},
        })
      ).data,
    {
      touches: TOUCHES,
      onSuccess: (report) => void navigate(`/intelligence/${report.id}`),
    },
  );
  return (
    <form
      className="space-y-4"
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        start.mutate();
      }}
    >
      <Field label="Name (optional)">
        {(props) => (
          <Input
            {...props}
            maxLength={255}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        )}
      </Field>
      <Field label="Papers">
        {(props) => (
          <Select
            {...props}
            className="w-full"
            value={scope}
            onChange={(e) => setScope(e.target.value)}
          >
            <option value="">Whole library</option>
            {collections.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
            <option value="chosen">Papers I choose</option>
          </Select>
        )}
      </Field>
      {chosen && <PaperPicker selected={papers} onChange={setPapers} max={300} />}
      <div className="flex justify-end">
        <Button
          type="submit"
          variant="primary"
          busy={start.isPending}
          disabled={chosen && papers.length < 2}
        >
          Start analysis
        </Button>
      </div>
    </form>
  );
}
