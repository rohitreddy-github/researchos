import { RelatedRow } from "@/components/PaperRow";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Badge } from "@/components/ui/Layout";
import { useApi } from "@/lib/queries";
import type { RelatedPaper } from "@/lib/types";
import type { TabProps } from "./shared";

export function OverviewTab({ paper, knowledge }: TabProps) {
  const related = useApi<RelatedPaper[]>(
    ["papers", "related", paper.id],
    `/papers/${paper.id}/related`,
    { enabled: paper.processing_status === "Ready" },
  );
  const groups: [string, string[]][] = [
    ["Methods", knowledge.data?.methods.map((m) => m.name) ?? []],
    ["Datasets", knowledge.data?.datasets.map((d) => d.name) ?? []],
    [
      "Results",
      knowledge.data?.metrics.filter((m) => m.value).map((m) => `${m.name} ${m.value}`) ??
        [],
    ],
  ];

  return (
    <div className="space-y-8">
      <section>
        <h2 className="mb-2 text-lg">Abstract</h2>
        <p className="max-w-3xl leading-7">
          {paper.abstract ?? (
            <span className="text-muted">No abstract was found in this paper.</span>
          )}
        </p>
      </section>
      {groups.map(
        ([name, values]) =>
          values.length > 0 && (
            <section key={name}>
              <h2 className="mb-2 text-lg">{name}</h2>
              <ul className="flex flex-wrap gap-1.5">
                {values.map((value) => (
                  <li key={value}>
                    <Badge className="px-2.5 py-1 text-[13px] text-ink">{value}</Badge>
                  </li>
                ))}
              </ul>
            </section>
          ),
      )}
      {paper.processing_status === "Ready" && (
        <section>
          <h2 className="mb-1 text-lg">Similar papers in your library</h2>
          <Loaded query={related} skeleton={<SkeletonList rows={2} className="h-16" />}>
            {(papers) =>
              papers.length ? (
                <ul className="divide-y">
                  {papers.slice(0, 5).map((p) => (
                    <RelatedRow key={p.paper_id} paper={p} />
                  ))}
                </ul>
              ) : (
                <p className="text-muted">Upload more papers to find similar ones.</p>
              )
            }
          </Loaded>
        </section>
      )}
    </div>
  );
}
