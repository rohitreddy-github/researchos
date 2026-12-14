import { lazy, Suspense, useMemo } from "react";
import { Skeleton } from "../ui/Feedback";
import { NODE_STYLES, tooltipStyle, useChartColors } from "./theme";

const EChart = lazy(() => import("./EChart"));

export interface NetworkNode {
  id: string;
  label: string;
  type: string;
  size: number;
  detail: string;
}

export function NetworkChart({
  nodes,
  edges,
  label,
  directed,
  selected,
  onSelect,
  className,
}: {
  nodes: NetworkNode[];
  edges: { source: string; target: string }[];
  label: string;
  directed?: boolean;
  selected: string | null;
  onSelect: (id: string | null) => void;
  className?: string;
}) {
  const colors = useChartColors();
  const option = useMemo(() => {
    const near = new Set<string>();
    if (selected) {
      near.add(selected);
      for (const e of edges) {
        if (e.source === selected) near.add(e.target);
        if (e.target === selected) near.add(e.source);
      }
    }
    const labelled = new Set(
      [...nodes]
        .sort((a, b) => b.size - a.size)
        .slice(0, 22)
        .map((n) => n.id),
    );
    const details = new Map(nodes.map((n) => [n.id, n]));
    return {
      animationDuration: 400,
      tooltip: {
        ...tooltipStyle(colors),
        confine: true,
        formatter: ({ dataType, data }: { dataType: string; data: { id: string } }) => {
          const node = dataType === "node" ? details.get(data.id) : undefined;
          if (!node) return "";
          const box = document.createElement("div");
          box.style.cssText = "max-width:280px;white-space:normal";
          const name = document.createElement("strong");
          name.textContent = node.label;
          const note = document.createElement("div");
          note.textContent = node.detail;
          box.append(name, note);
          return box;
        },
      },
      series: [
        {
          type: "graph",
          layout: "force",
          roam: true,
          zoom: window.innerWidth < 640 ? 0.55 : 0.85,
          scaleLimit: { min: 0.3, max: 6 },
          draggable: true,
          force: {
            repulsion: nodes.length > 120 ? 90 : 190,
            edgeLength: [40, 120],
            gravity: 0.2,
            friction: 0.2,
            // Labels are only kept apart once the points stand still.
            layoutAnimation: false,
          },
          edgeSymbol: directed ? ["none", "arrow"] : undefined,
          edgeSymbolSize: 7,
          emphasis: { focus: "adjacency", label: { show: true } },
          labelLayout: { hideOverlap: true },
          data: nodes.map((node) => {
            const style = NODE_STYLES[node.type] ?? NODE_STYLES.author;
            const color = style.color(colors);
            return {
              id: node.id,
              name: node.id,
              symbol: style.symbol,
              symbolSize: 10 + Math.min(26, Math.sqrt(node.size) * 6),
              itemStyle: {
                color: style.filled ? color : colors.surface,
                borderColor: style.filled ? colors.surface : color,
                borderWidth: 2,
                opacity: selected && !near.has(node.id) ? 0.2 : 1,
              },
              label: {
                show: labelled.has(node.id) || near.has(node.id),
                position: "right",
                color: colors.ink,
                opacity: selected && !near.has(node.id) ? 0.2 : 1,
                fontSize: 12,
                formatter: () =>
                  node.label.length > 34 ? `${node.label.slice(0, 33)}…` : node.label,
              },
            };
          }),
          links: edges.map((edge) => ({
            ...edge,
            lineStyle: {
              color: colors.muted,
              width: 1,
              opacity: !selected
                ? 0.35
                : edge.source === selected || edge.target === selected
                  ? 0.9
                  : 0.06,
            },
          })),
        },
      ],
    };
  }, [nodes, edges, colors, directed, selected]);

  return (
    <Suspense fallback={<Skeleton className={className} />}>
      <EChart option={option} label={label} className={className} onSelect={onSelect} />
    </Suspense>
  );
}
