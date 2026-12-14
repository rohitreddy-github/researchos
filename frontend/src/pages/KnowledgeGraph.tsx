import { Waypoints } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { NetworkNode } from "@/components/charts/NetworkChart";
import { NodeSymbol } from "@/components/charts/Legend";
import { NetworkView } from "@/components/charts/NetworkView";
import { buttonClass } from "@/components/ui/buttonClass";
import { EmptyState, Loaded, Skeleton } from "@/components/ui/Feedback";
import { Checkbox, Input, Select } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { plural } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useApi, useCollections } from "@/lib/queries";
import type { KnowledgeGraph as Graph } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const KINDS: [string, string, string][] = [
  ["topic", "Topics", "topic"],
  ["method", "Methods", "method"],
  ["dataset", "Datasets", "dataset"],
  ["author", "Authors", "author"],
  ["organization", "Organizations", "organization"],
  ["venue", "Venues", "venue"],
];
const DEFAULT = "topic,method,dataset";

export default function KnowledgeGraph() {
  useTitle("Knowledge graph");
  const [url, setUrl] = useUrlState();
  const types = (url.types ?? DEFAULT).split(",");
  const collections = useCollections();
  const graph = useApi<Graph>(["papers", "graph"], "/knowledge-graph", {
    params: {
      types: types.join(","),
      collection_id: url.collection,
      paper_id: url.paper,
      max_nodes: url.max ?? 80,
    },
    keepPrevious: true,
  });
  const toggle = (type: string, on: boolean) => {
    const next = KINDS.map(([id]) => id).filter((id) =>
      id === type ? on : types.includes(id),
    );
    if (next.length) setUrl({ types: next.join(",") });
  };

  return (
    <>
      <PageHeader
        title="Knowledge graph"
        description="What your papers have in common: topics, methods, datasets and people."
      />
      <div className="mb-5 flex flex-wrap items-center gap-x-5 gap-y-3">
        <fieldset className="flex flex-wrap gap-x-5 gap-y-2">
          <legend className="sr-only">Show</legend>
          {KINDS.map(([id, name]) => (
            <Checkbox
              key={id}
              label={name}
              className="text-sm [&_input]:mt-0.5"
              checked={types.includes(id)}
              onChange={(e) => toggle(id, e.target.checked)}
            />
          ))}
        </fieldset>
        <div className="flex flex-wrap gap-2 sm:ml-auto">
          <Select
            aria-label="Collection"
            value={url.collection ?? ""}
            onChange={(e) => setUrl({ collection: e.target.value || null, paper: null })}
          >
            <option value="">Whole library</option>
            {collections.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
          <Select
            aria-label="Number of points"
            value={url.max ?? "80"}
            onChange={(e) => setUrl({ max: e.target.value })}
          >
            {["40", "80", "150", "300"].map((n) => (
              <option key={n} value={n}>
                Up to {n} points
              </option>
            ))}
          </Select>
        </div>
      </div>
      <Loaded query={graph} skeleton={<Skeleton className="h-[65vh]" />}>
        {(data) =>
          data.nodes.length ? (
            <GraphView graph={data} types={types} />
          ) : (
            <EmptyState icon={Waypoints} title="Nothing to connect yet">
              The graph is drawn from processed papers. Upload a few, or choose other kinds
              above.
            </EmptyState>
          )
        }
      </Loaded>
    </>
  );
}

const typeName = (type: string) =>
  type === "paper"
    ? "Paper"
    : (KINDS.find(([id]) => id === type)?.[1].slice(0, -1) ?? type);

function GraphView({ graph, types }: { graph: Graph; types: string[] }) {
  const [url, setUrl] = useUrlState();
  const [picked, setPicked] = useState<string | null>(null);
  const [text, setText] = useState("");
  const nodes = useMemo<NetworkNode[]>(
    () =>
      graph.nodes.map((n) => ({
        id: n.id,
        label: n.label,
        type: n.type,
        size: n.degree,
        detail: `${typeName(n.type)}, ${plural(n.degree, "connection")}`,
      })),
    [graph],
  );
  const byId = useMemo(() => new Map(graph.nodes.map((n) => [n.id, n])), [graph]);
  // The selection can disappear when the filters change.
  const selected = picked && byId.has(picked) ? picked : null;
  const node = selected ? byId.get(selected) : undefined;
  const neighbours = useMemo(() => {
    if (!selected) return [];
    const ids = new Set(
      graph.edges.flatMap((e) =>
        e.source === selected ? [e.target] : e.target === selected ? [e.source] : [],
      ),
    );
    return graph.nodes.filter((n) => ids.has(n.id)).sort((a, b) => b.degree - a.degree);
  }, [graph, selected]);
  const listed = graph.nodes
    .filter((n) => n.label.toLowerCase().includes(text.trim().toLowerCase()))
    .sort((a, b) => b.degree - a.degree);

  return (
    <NetworkView
      nodes={nodes}
      edges={graph.edges}
      label={`Network of ${plural(graph.nodes.length, "paper and concept", "papers and concepts")}`}
      legend={[
        ["paper", "Paper"],
        ...KINDS.filter(([id]) => types.includes(id)).map(
          ([id]) => [id, typeName(id)] as [string, string],
        ),
      ]}
      selected={selected}
      onSelect={setPicked}
      view={url.view ?? "graph"}
      onView={(view) => setUrl({ view: view === "graph" ? null : view })}
      details={
        node ? (
          <>
            <p className="flex items-center gap-1.5 text-sm text-muted">
              <NodeSymbol type={node.type} /> {typeName(node.type)}
            </p>
            <h2 className="mt-1 text-lg leading-snug">{node.label}</h2>
            <NodeLinks node={node} />
            <h3 className="mb-1 mt-5 text-[15px]">Connected to</h3>
            <ul className="max-h-[40vh] divide-y overflow-y-auto text-sm">
              {neighbours.map((n) => (
                <li key={n.id}>
                  <button
                    type="button"
                    onClick={() => setPicked(n.id)}
                    className="flex w-full items-center gap-2 py-2 text-left hover:text-primary-text"
                  >
                    <NodeSymbol type={n.type} /> {n.label}
                  </button>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <p className="text-sm text-muted">
            {graph.shown_entities < graph.total_entities
              ? `The ${graph.shown_entities} most connected of ${graph.total_entities} concepts are shown.`
              : `${plural(graph.total_entities, "concept")} found in your papers.`}
          </p>
        )
      }
      list={
        <>
          <Input
            type="search"
            aria-label="Find in the list"
            placeholder="Find in the list"
            className="mb-2 max-w-sm"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <ul className="divide-y">
            {listed.map((n) => (
              <li key={n.id} className="flex flex-wrap items-center gap-x-3 py-2.5 text-sm">
                <NodeSymbol type={n.type} />
                <button
                  type="button"
                  className="text-left font-medium hover:text-primary-text"
                  onClick={() => {
                    setPicked(n.id);
                    setUrl({ view: null });
                  }}
                >
                  {n.label}
                </button>
                <span className="text-muted">
                  {typeName(n.type)}, {plural(n.degree, "connection")}
                </span>
              </li>
            ))}
          </ul>
        </>
      }
    />
  );
}

function NodeLinks({ node }: { node: Graph["nodes"][number] }) {
  const term = encodeURIComponent(node.label);
  const to = node.paper_id
    ? `/papers/${node.paper_id}`
    : node.type === "author"
      ? `/library?author=${term}`
      : node.type === "topic"
        ? `/library?topic=${term}`
        : `/search?q=${term}`;
  return (
    <Link to={to} className={buttonClass("secondary", "sm", "mt-3")}>
      {node.paper_id
        ? "Open paper"
        : to.startsWith("/search")
          ? "Search for it"
          : "Show papers"}
    </Link>
  );
}
