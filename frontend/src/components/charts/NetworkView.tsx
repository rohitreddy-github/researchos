import type { ReactNode } from "react";
import { Tabs } from "../ui/Layout";
import { NodeSymbol } from "./Legend";
import { NetworkChart, type NetworkNode } from "./NetworkChart";

/** A network with its legend and the details of the selected node, or the same as a list. */
export function NetworkView({
  nodes,
  edges,
  label,
  legend,
  directed,
  selected,
  onSelect,
  details,
  view,
  onView,
  list,
}: {
  nodes: NetworkNode[];
  edges: { source: string; target: string }[];
  label: string;
  legend: [type: string, name: string][];
  directed?: boolean;
  selected: string | null;
  onSelect: (id: string | null) => void;
  details: ReactNode;
  view: string;
  onView: (view: string) => void;
  list: ReactNode;
}) {
  return (
    <Tabs
      value={view}
      onChange={onView}
      tabs={[
        {
          id: "graph",
          label: "Graph",
          content: (
            <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
              <div className="min-w-0">
                <ul className="mb-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
                  {legend.map(([type, name]) => (
                    <li key={type} className="flex items-center gap-1.5">
                      <NodeSymbol type={type} /> {name}
                    </li>
                  ))}
                </ul>
                <div className="overflow-hidden rounded-xl bg-card">
                  <NetworkChart
                    nodes={nodes}
                    edges={edges}
                    label={label}
                    directed={directed}
                    selected={selected}
                    onSelect={onSelect}
                    className="h-[65vh] min-h-96"
                  />
                </div>
                <p className="mt-2 text-[13px] text-muted">
                  Scroll to zoom, drag to move. Select a point for its details.
                </p>
              </div>
              <aside aria-label="Details" aria-live="polite">
                {details}
              </aside>
            </div>
          ),
        },
        { id: "list", label: "List", content: list },
      ]}
    />
  );
}
