import { Quote as QuoteIcon } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { NodeSymbol } from "@/components/charts/Legend";
import type { NetworkNode } from "@/components/charts/NetworkChart";
import { NetworkView } from "@/components/charts/NetworkView";
import { OutsideLink } from "@/components/SuggestedReading";
import { EmptyState, Loaded, Skeleton } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { Badge, PageHeader } from "@/components/ui/Layout";
import { byline, formatNumber, plural } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useApi } from "@/lib/queries";
import type { CitationGraph } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

type Work = CitationGraph["nodes"][number];

export default function CitationExplorer() {
  useTitle("Citations");
  const [url, setUrl] = useUrlState();
  const graph = useApi<CitationGraph>(["papers", "citation-graph"], "/citations/graph", {
    params: { min_citations: url.min ?? 2 },
    keepPrevious: true,
  });
  return (
    <>
      <PageHeader
        title="Citations"
        description="Which of your papers cite each other, and which works they share."
        actions={
          <Select
            aria-label="Works outside your library"
            value={url.min ?? "2"}
            onChange={(e) => setUrl({ min: e.target.value })}
          >
            <option value="1">All cited works</option>
            <option value="2">Cited by 2 or more</option>
            <option value="3">Cited by 3 or more</option>
            <option value="5">Cited by 5 or more</option>
          </Select>
        }
      />
      <Loaded query={graph} skeleton={<Skeleton className="h-[65vh]" />}>
        {(data) =>
          data.nodes.length ? (
            <View graph={data} />
          ) : (
            <EmptyState icon={QuoteIcon} title="No citations yet">
              References are read from the bibliography of each paper that you upload.
            </EmptyState>
          )
        }
      </Loaded>
    </>
  );
}

function View({ graph }: { graph: CitationGraph }) {
  const [url, setUrl] = useUrlState();
  const [picked, setPicked] = useState<string | null>(null);
  const byId = useMemo(() => new Map(graph.nodes.map((n) => [n.id, n])), [graph]);
  const selected = picked && byId.has(picked) ? picked : null;
  const work = selected ? byId.get(selected) : undefined;
  const nodes = useMemo<NetworkNode[]>(
    () =>
      graph.nodes.map((n) => ({
        id: n.id,
        label: n.title,
        type: n.type,
        size: n.type === "library" ? 4 + n.cited_by * 3 : n.cited_by,
        detail: `${byline(n)}. Cited by ${n.cited_by} of your papers`,
      })),
    [graph],
  );
  const linked = (from: "source" | "target", to: "source" | "target") =>
    graph.edges
      .filter((e) => e[from] === selected)
      .map((e) => byId.get(e[to]))
      .filter((n) => n !== undefined);
  const ranked = useMemo(
    () => [...graph.nodes].sort((a, b) => b.cited_by - a.cited_by || b.cites - a.cites),
    [graph],
  );

  return (
    <NetworkView
      directed
      nodes={nodes}
      edges={graph.edges}
      label={`Citation network of ${plural(graph.nodes.length, "work")}`}
      legend={[
        ["library", "In your library"],
        ["external", "Cited, not in your library"],
      ]}
      selected={selected}
      onSelect={setPicked}
      view={url.view ?? "graph"}
      onView={(view) => setUrl({ view: view === "graph" ? null : view })}
      details={
        work ? (
          <>
            <WorkTitle work={work} className="text-lg font-semibold leading-snug" />
            <p className="mt-1 text-sm text-muted">{byline(work)}</p>
            <Works
              title="Cited by"
              works={linked("target", "source")}
              onSelect={setPicked}
            />
            <Works title="Cites" works={linked("source", "target")} onSelect={setPicked} />
          </>
        ) : (
          <p className="text-sm text-muted">
            {formatNumber(graph.reference_count)} references were read from your papers. An
            arrow points from a paper to the work it cites.
          </p>
        )
      }
      list={
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-muted">
              <tr className="border-b">
                <th scope="col" className="py-2 pr-4 font-medium">
                  Work
                </th>
                <th
                  scope="col"
                  className="whitespace-nowrap py-2 pr-4 text-right font-medium"
                >
                  Cited by your papers
                </th>
                <th scope="col" className="whitespace-nowrap py-2 text-right font-medium">
                  References
                </th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {ranked.map((n) => (
                <tr key={n.id}>
                  <td className="py-2.5 pr-4">
                    <WorkTitle work={n} className="font-medium" />{" "}
                    {n.type === "library" && <Badge tone="primary">In your library</Badge>}
                    <span className="block text-[13px] text-muted">{byline(n)}</span>
                  </td>
                  <td className="py-2.5 pr-4 text-right tabular-nums">{n.cited_by}</td>
                  <td className="py-2.5 text-right tabular-nums">
                    {n.type === "library" ? n.cites : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      }
    />
  );
}

function WorkTitle({ work, className }: { work: Work; className: string }) {
  return work.type === "library" ? (
    <Link to={`/papers/${work.id}`} className={`${className} hover:text-primary-text`}>
      {work.title}
    </Link>
  ) : (
    <OutsideLink
      doi={work.doi}
      title={work.title}
      className={`${className} hover:text-primary-text`}
    />
  );
}

function Works({
  title,
  works,
  onSelect,
}: {
  title: string;
  works: Work[];
  onSelect: (id: string) => void;
}) {
  if (!works.length) return null;
  return (
    <>
      <h3 className="mb-1 mt-5 text-[15px]">
        {title} ({works.length})
      </h3>
      <ul className="max-h-[30vh] divide-y overflow-y-auto text-sm">
        {works.map((work) => (
          <li key={work.id}>
            <button
              type="button"
              onClick={() => onSelect(work.id)}
              className="flex w-full items-start gap-2 py-2 text-left hover:text-primary-text [&_svg]:mt-1"
            >
              <NodeSymbol type={work.type} /> {work.title}
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
