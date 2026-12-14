import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { Quote } from "@/components/Evidence";
import { ExportMenu } from "@/components/ExportMenu";
import { ModeBadge } from "@/components/Status";
import { Dialog } from "@/components/ui/Dialog";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { PageHeader } from "@/components/ui/Layout";
import { byline, formatDate, plural } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useApi } from "@/lib/queries";
import type { Comparison } from "@/lib/types";

export default function ComparisonDetails() {
  const { id = "" } = useParams();
  const comparison = useApi<Comparison>(["comparisons", id], `/compare/${id}`);
  useTitle(comparison.data?.name ?? "Comparison");
  return (
    <Loaded query={comparison} skeleton={<SkeletonList rows={6} className="h-24" />}>
      {(data) => <Details comparison={data} />}
    </Loaded>
  );
}

type Paper = Comparison["data"]["papers"][number];
interface OpenCell {
  paper: Paper;
  category: string;
  sources: { page: number | null; text: string }[];
}

function Details({ comparison }: { comparison: Comparison }) {
  const { data } = comparison;
  const [cell, setCell] = useState<OpenCell | null>(null);
  return (
    <>
      <PageHeader
        title={comparison.name ?? "Comparison"}
        description={
          <div className="flex flex-wrap items-center gap-3">
            <span>{formatDate(comparison.created_at)}</span>
            <ModeBadge mode={data.mode} />
          </div>
        }
        actions={
          <>
            <AddToProject type="comparison" id={comparison.id} size="md" />
            <ExportMenu
              path={`/compare/${comparison.id}/export`}
              name="comparison"
              formats={["pdf", "md", "csv"]}
            />
          </>
        }
      />
      {data.key_differences.length > 0 && (
        <section className="mb-6 max-w-3xl">
          <h2 className="mb-2 text-lg">Key differences</h2>
          <ul className="list-disc space-y-1.5 pl-5 marker:text-muted">
            {data.key_differences.map((difference) => (
              <li key={difference}>{difference}</li>
            ))}
          </ul>
        </section>
      )}
      {data.recommendation && (
        <section className="mb-8 max-w-3xl">
          <h2 className="mb-2 text-lg">Which one to read first</h2>
          <p className="leading-7">{data.recommendation}</p>
        </section>
      )}

      <div
        role="region"
        aria-label="Comparison table"
        tabIndex={0}
        className="max-h-[80vh] overflow-auto rounded-xl border"
      >
        <table
          className="w-full table-fixed border-separate border-spacing-0 text-sm"
          style={{ minWidth: `${9 + 16 * data.papers.length}rem` }}
        >
          <thead>
            <tr>
              <th
                scope="col"
                className="sticky left-0 top-0 z-20 w-28 border-b border-r bg-card p-3 sm:w-36"
              >
                <span className="sr-only">Category</span>
              </th>
              {data.papers.map((paper) => (
                <th
                  key={paper.id}
                  scope="col"
                  className="sticky top-0 z-10 border-b bg-card p-3 text-left align-top"
                >
                  <Link to={`/papers/${paper.id}`} className="hover:text-primary-text">
                    {paper.title}
                  </Link>
                  <span className="mt-0.5 block text-[13px] font-normal text-muted">
                    {byline(paper)}
                    {paper.venue && `, ${paper.venue}`}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.categories.map(({ category, details, sources }) => (
              <tr key={category} className="[&:not(:last-child)>*]:border-b">
                <th
                  scope="row"
                  className="sticky left-0 border-r bg-canvas p-3 text-left align-top font-semibold"
                >
                  {category}
                </th>
                {data.papers.map((paper) => {
                  const found = sources[paper.id] ?? [];
                  return (
                    <td key={paper.id} className="p-3 align-top leading-relaxed">
                      {details[paper.id] ?? <span className="text-muted">Not stated</span>}
                      {found.length > 0 && (
                        <button
                          type="button"
                          className="mt-1.5 block text-[13px] font-medium text-primary-text hover:underline"
                          onClick={() => setCell({ paper, category, sources: found })}
                        >
                          {plural(found.length, "source")}
                        </button>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Dialog
        open={cell !== null}
        onOpenChange={() => setCell(null)}
        title={cell?.category ?? ""}
        description={cell?.paper.title}
      >
        <div className="space-y-4">
          {cell?.sources.map((source, i) => (
            <Quote key={i} text={source.text} page={source.page} paper={cell.paper} />
          ))}
        </div>
      </Dialog>
    </>
  );
}
