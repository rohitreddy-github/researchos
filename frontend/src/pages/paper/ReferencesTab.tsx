import { Link } from "react-router-dom";
import { OutsideLink } from "@/components/SuggestedReading";
import { Loaded } from "@/components/ui/Feedback";
import { Badge } from "@/components/ui/Layout";
import { byline, plural } from "@/lib/format";
import { useApi } from "@/lib/queries";
import type { PaperCitations, PaperDetail } from "@/lib/types";

export function ReferencesTab({ paper }: { paper: PaperDetail }) {
  const citations = useApi<PaperCitations>(
    ["papers", "citations", paper.id],
    `/papers/${paper.id}/citations`,
  );
  return (
    <Loaded query={citations}>
      {({ references, cited_by }) => (
        <div className="space-y-8">
          {cited_by.length > 0 && (
            <section>
              <h2 className="mb-1 text-lg">Cited by papers in your library</h2>
              <ul className="divide-y">
                {cited_by.map((p) => (
                  <li key={p.paper_id} className="py-2.5">
                    <Link
                      to={`/papers/${p.paper_id}`}
                      className="font-medium hover:text-primary-text"
                    >
                      {p.title}
                    </Link>
                    <p className="text-sm text-muted">{byline(p)}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <section>
            <h2 className="mb-1 text-lg">
              {references.length ? plural(references.length, "reference") : "References"}
            </h2>
            {references.length === 0 && (
              <p className="text-muted">No bibliography was found in this paper.</p>
            )}
            <ol className="divide-y">
              {references.map((ref) => (
                <li key={ref.index} className="grid grid-cols-[2.25rem_1fr] py-2.5 text-sm">
                  <span className="tabular-nums text-muted">{ref.index}</span>
                  <div className="min-w-0">
                    {ref.title ? (
                      <>
                        {ref.paper_id ? (
                          <span className="inline-flex flex-wrap items-center gap-2">
                            <Link
                              to={`/papers/${ref.paper_id}`}
                              className="font-medium hover:text-primary-text"
                            >
                              {ref.title}
                            </Link>
                            <Badge tone="success">In your library</Badge>
                          </span>
                        ) : (
                          <OutsideLink
                            doi={ref.doi}
                            title={ref.title}
                            className="font-medium hover:text-primary-text"
                          />
                        )}
                        <p className="text-muted">{byline(ref)}</p>
                      </>
                    ) : (
                      <p className="text-muted [overflow-wrap:anywhere]">{ref.raw_text}</p>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </Loaded>
  );
}
