import { Pencil } from "lucide-react";
import { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { EvidenceMargin, type Source } from "@/components/Evidence";
import { ExportMenu } from "@/components/ExportMenu";
import { Markdown, type CiteSelection } from "@/components/Markdown";
import { ModeBadge } from "@/components/Status";
import { Button, IconButton } from "@/components/ui/Button";
import { Loaded, SkeletonList, Spinner } from "@/components/ui/Feedback";
import { Input, Textarea } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { isRunning, useAction, useApi } from "@/lib/queries";
import type { Review, ReviewSection } from "@/lib/types";

export default function ReviewDetails() {
  const { id = "" } = useParams();
  const review = useApi<Review>(["reviews", id], `/literature-review/${id}`, {
    refetchInterval: (data) => (data && isRunning(data.status) ? 2500 : false),
  });
  useTitle(review.data?.title ?? "Literature review");
  return (
    <Loaded query={review} skeleton={<SkeletonList rows={5} className="h-32" />}>
      {(data) => <Details review={data} />}
    </Loaded>
  );
}

const anchor = (section: ReviewSection) => `section-${section.order_index}`;

function Details({ review }: { review: Review }) {
  const [selection, setSelection] = useState<CiteSelection | null>(null);
  const running = isRunning(review.status);
  const sources = useMemo<Source[]>(
    () => (review.citations ?? []).map((c) => ({ ...c, passages: c.evidence })),
    [review.citations],
  );
  const numbers = useMemo(() => sources.map((s) => s.number), [sources]);

  return (
    <>
      <PageHeader
        title={<Title key={review.title} review={review} />}
        description={
          <div className="flex flex-wrap items-center gap-3">
            <span>{formatDate(review.created_at)}</span>
            <ModeBadge mode={review.mode} />
          </div>
        }
        actions={
          review.status === "completed" && (
            <>
              <AddToProject type="review" id={review.id} size="md" />
              <ExportMenu
                path={`/literature-review/${review.id}/export`}
                name="literature-review"
                formats={["pdf", "md"]}
              />
            </>
          )
        }
      />
      {running && (
        <p
          role="status"
          className="mb-6 flex items-center gap-3 rounded-xl bg-primary-soft px-5 py-3 text-sm text-primary-text"
        >
          <Spinner className="size-4" />
          Writing the review. You can leave this page; it continues in the background.
        </p>
      )}
      {review.status === "failed" && (
        <p
          role="alert"
          className="mb-6 rounded-xl bg-danger/10 px-5 py-3 text-sm text-danger-text"
        >
          {review.error ?? "The review could not be written."}
        </p>
      )}
      {review.sections.length > 0 && (
        <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_19rem]">
          <div className="min-w-0 space-y-9">
            {review.sections.map((section) => (
              <Section
                key={section.id}
                reviewId={review.id}
                section={section}
                numbers={numbers}
                active={selection?.number}
                onCite={setSelection}
                editable={!running}
              />
            ))}
          </div>
          <div className="space-y-6 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:self-start lg:overflow-y-auto">
            <nav aria-label="Sections" className="hidden text-sm lg:block">
              <h2 className="mb-1.5 text-[15px]">Sections</h2>
              <ul className="space-y-1">
                {review.sections.map((section) => (
                  <li key={section.id}>
                    <a href={`#${anchor(section)}`} className="text-muted hover:text-ink">
                      {section.title}
                    </a>
                  </li>
                ))}
              </ul>
            </nav>
            <div>
              <h2 className="mb-1.5 text-[15px]">Sources</h2>
              <EvidenceMargin
                sources={sources}
                selection={selection}
                onSelect={setSelection}
              />
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function Title({ review }: { review: Review }) {
  const [text, setText] = useState<string | null>(null);
  const save = useAction(
    (title: string) => api.patch(`/literature-review/${review.id}`, { title }),
    { touches: ["reviews", "dashboard"], onSuccess: () => setText(null) },
  );
  if (text === null) {
    return (
      <span className="inline-flex items-start gap-1">
        {review.title ?? review.topic ?? "Literature review"}
        <IconButton
          label="Rename review"
          className="size-8"
          onClick={() => setText(review.title ?? "")}
        >
          <Pencil className="size-3.5" />
        </IconButton>
      </span>
    );
  }
  return (
    <form
      className="flex gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (text.trim()) save.mutate(text.trim());
      }}
    >
      <Input
        autoFocus
        aria-label="Title"
        maxLength={255}
        className="w-96 max-w-full font-normal"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Button type="submit" variant="primary" busy={save.isPending}>
        Save
      </Button>
      <Button variant="ghost" onClick={() => setText(null)}>
        Cancel
      </Button>
    </form>
  );
}

function Section({
  reviewId,
  section,
  numbers,
  active,
  onCite,
  editable,
}: {
  reviewId: string;
  section: ReviewSection;
  numbers: number[];
  active: number | undefined;
  onCite: (selection: CiteSelection) => void;
  editable: boolean;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const save = useAction(
    (content: string) =>
      api.put(`/literature-review/${reviewId}/sections/${section.id}`, { content }),
    { touches: ["reviews"], success: "Section saved", onSuccess: () => setDraft(null) },
  );
  return (
    <section id={anchor(section)} className="scroll-mt-20">
      <div className="mb-2 flex items-center gap-1">
        <h2 className="text-xl">{section.title}</h2>
        {editable && draft === null && (
          <IconButton
            label={`Edit ${section.title}`}
            className="size-8"
            onClick={() => setDraft(section.content ?? "")}
          >
            <Pencil className="size-3.5" />
          </IconButton>
        )}
      </div>
      {draft === null ? (
        section.content ? (
          <Markdown citations={numbers} active={active} onCite={onCite}>
            {section.content}
          </Markdown>
        ) : (
          <p className="text-muted">This section is empty.</p>
        )
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate(draft);
          }}
        >
          <Textarea
            autoFocus
            aria-label={`Text of ${section.title}`}
            className="min-h-72 font-mono text-[13px] leading-relaxed"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
          />
          <div className="mt-2 flex flex-wrap items-center justify-end gap-2">
            <p className="mr-auto text-[13px] text-muted">
              Markdown. Keep numbers such as [1] to keep the citation.
            </p>
            <Button onClick={() => setDraft(null)}>Cancel</Button>
            <Button type="submit" variant="primary" busy={save.isPending}>
              Save section
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}
