import { ChevronLeft, FileText } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { EvidenceList } from "@/components/EvidenceList";
import { LevelBadge } from "@/components/Status";
import { Button } from "@/components/ui/Button";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Badge, PageHeader } from "@/components/ui/Layout";
import { percent } from "@/lib/format";
import { GAP_TYPES } from "@/lib/gaps";
import { useTitle } from "@/lib/hooks";
import { useApi } from "@/lib/queries";
import type { Gap } from "@/lib/types";
import type { ReviewDraft } from "./Reviews";

export default function GapDetails() {
  const { id = "" } = useParams();
  const gap = useApi<Gap>(["gap-reports", "gap", id], `/research-gap/gaps/${id}`);
  useTitle(gap.data?.title ?? "Research gap");
  return (
    <Loaded query={gap} skeleton={<SkeletonList rows={4} className="h-32" />}>
      {(data) => <Details gap={data} />}
    </Loaded>
  );
}

function Details({ gap }: { gap: Gap }) {
  const navigate = useNavigate();
  const writeReview = () => {
    const titles = new Map(gap.evidence.map((e) => [e.paper_id, e.title]));
    const draft: ReviewDraft = {
      topic: gap.title,
      papers: [...titles].slice(0, 30).map(([id, title]) => ({ id, title })),
    };
    void navigate("/reviews", { state: draft });
  };
  return (
    <>
      <Link
        to={`/intelligence/${gap.report_id}`}
        className="mb-3 inline-flex items-center gap-1 text-sm text-muted hover:text-ink"
      >
        <ChevronLeft aria-hidden className="size-4" /> Back to the analysis
      </Link>
      <PageHeader
        title={gap.title}
        description={
          <div className="flex flex-wrap gap-1.5">
            <Badge>{GAP_TYPES[gap.gap_type] ?? gap.gap_type}</Badge>
            <LevelBadge name="novelty" level={gap.novelty} />
            <Badge>{percent(gap.confidence)} confidence</Badge>
          </div>
        }
        actions={
          <>
            <Button variant="primary" onClick={writeReview}>
              <FileText aria-hidden className="size-4" /> Write a review on this
            </Button>
            <AddToProject type="gap" id={gap.id} size="md" />
          </>
        }
      />
      <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="space-y-8">
          <section className="max-w-3xl space-y-3 leading-7">
            <p>{gap.description}</p>
            <h2 className="pt-3 text-lg">Why this is a gap</h2>
            <p>{gap.reasoning}</p>
          </section>
          <section>
            <h2 className="mb-1 text-lg">Research questions</h2>
            {gap.questions.length === 0 && (
              <p className="text-muted">No questions were written for this gap.</p>
            )}
            <ul className="divide-y">
              {gap.questions.map((question) => (
                <li key={question.id} className="max-w-3xl py-5">
                  <h3 className="text-[17px] leading-snug">{question.question}</h3>
                  <p className="mt-1.5 leading-relaxed">{question.motivation}</p>
                  <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[8rem_1fr]">
                    <dt className="text-muted">Feasibility</dt>
                    <dd>{question.feasibility}</dd>
                    <dt className="text-muted">Expected impact</dt>
                    <dd>{question.expected_impact}</dd>
                  </dl>
                  <div className="mt-3 flex flex-wrap items-center gap-3">
                    <LevelBadge name="novelty" level={question.novelty} />
                    <AddToProject type="question" id={question.id} />
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <aside aria-label="Evidence">
          <h2 className="mb-3 text-lg">Evidence</h2>
          <EvidenceList evidence={gap.evidence} />
        </aside>
      </div>
    </>
  );
}
