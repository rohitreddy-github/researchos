import { FileText, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { RunStatusBadge } from "@/components/Status";
import { Button, IconButton } from "@/components/ui/Button";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { Field, Input } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { isRunning, useAction, useApi } from "@/lib/queries";
import type { ReviewSummary } from "@/lib/types";

const TOUCHES = ["reviews", "dashboard"];

/** What another page can prefill: papers from the library, a topic from a research gap. */
export interface ReviewDraft {
  papers?: PickedPaper[];
  topic?: string;
}

export default function Reviews() {
  useTitle("Literature reviews");
  const draft = (useLocation().state ?? {}) as ReviewDraft;
  const [open, setOpen] = useState(Boolean(draft.papers ?? draft.topic));
  const reviews = useApi<ReviewSummary[]>(["reviews"], "/literature-review", {
    refetchInterval: (items) => (items?.some((r) => isRunning(r.status)) ? 3000 : false),
  });
  const remove = useAction((id: string) => api.delete(`/literature-review/${id}`), {
    touches: TOUCHES,
  });

  return (
    <>
      <PageHeader
        title="Literature reviews"
        description="Draft a review from your papers, with a citation for every statement, then edit it."
        actions={
          <Button variant="primary" onClick={() => setOpen(true)}>
            <Plus aria-hidden className="size-4" /> New review
          </Button>
        }
      />
      <Loaded query={reviews}>
        {(items) =>
          items.length ? (
            <ul className="divide-y border-y">
              {items.map((review) => (
                <li key={review.id} className="flex items-start gap-3 py-4">
                  <div className="min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/reviews/${review.id}`}
                        className="font-semibold hover:text-primary-text"
                      >
                        {review.title ?? review.topic ?? "Literature review"}
                      </Link>
                      <RunStatusBadge status={review.status} />
                    </span>
                    <p className="mt-0.5 text-sm text-muted">
                      {timeAgo(review.created_at)}
                    </p>
                  </div>
                  <ConfirmButton
                    title="Delete this review?"
                    description="The text and your edits will be deleted. This cannot be undone."
                    action="Delete review"
                    onConfirm={() => remove.mutate(review.id)}
                    trigger={(confirm) => (
                      <IconButton label="Delete review" onClick={confirm}>
                        <Trash2 className="size-4" />
                      </IconButton>
                    )}
                  />
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              icon={FileText}
              title="No literature reviews yet"
              action={
                <Button variant="primary" onClick={() => setOpen(true)}>
                  Write a review
                </Button>
              }
            >
              Enter a topic, choose papers, or both. The draft has an introduction, a
              synthesis of methods and findings, open problems and a reference list.
            </EmptyState>
          )
        }
      </Loaded>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="New literature review"
        className="max-w-xl"
      >
        <NewReview draft={draft} />
      </Dialog>
    </>
  );
}

function NewReview({ draft }: { draft: ReviewDraft }) {
  const navigate = useNavigate();
  const [topic, setTopic] = useState(draft.topic ?? "");
  const [papers, setPapers] = useState(draft.papers ?? []);
  const create = useAction(
    async () =>
      (
        await api.post<ReviewSummary>("/literature-review", {
          topic: topic.trim() || null,
          paper_ids: papers.length ? papers.map((p) => p.id) : null,
        })
      ).data,
    { touches: TOUCHES, onSuccess: (review) => void navigate(`/reviews/${review.id}`) },
  );
  return (
    <form
      className="space-y-4"
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        create.mutate();
      }}
    >
      <Field label="Topic" hint="Without chosen papers, the most relevant ones are used.">
        {(props) => (
          <Input
            {...props}
            placeholder="For example: efficient fine-tuning of language models"
            maxLength={500}
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
        )}
      </Field>
      <PaperPicker selected={papers} onChange={setPapers} max={30} />
      <div className="flex justify-end">
        <Button
          type="submit"
          variant="primary"
          busy={create.isPending}
          disabled={!topic.trim() && !papers.length}
        >
          Write review
        </Button>
      </div>
    </form>
  );
}
