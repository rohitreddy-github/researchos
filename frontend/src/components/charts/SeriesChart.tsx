import { Table2, TrendingUp } from "lucide-react";
import { lazy, Suspense, useMemo, useState, type ReactNode } from "react";
import { IconButton } from "../ui/Button";
import { Skeleton } from "../ui/Feedback";
import { Card } from "../ui/Layout";
import { tooltipStyle, useChartColors } from "./theme";

const EChart = lazy(() => import("./EChart"));

export interface Point {
  label: string;
  value: number;
}

/** One series over time or over years, with the same numbers available as a table. */
export function SeriesChart({
  title,
  total,
  points,
  kind,
  format = String,
  empty,
}: {
  title: string;
  total?: ReactNode;
  points: Point[];
  kind: "line" | "bar";
  format?: (value: number) => string;
  empty: string;
}) {
  const colors = useChartColors();
  const [table, setTable] = useState(false);
  const hasData = points.some((p) => p.value > 0);

  const option = useMemo(
    () => ({
      animationDuration: 300,
      grid: { left: 4, right: 12, top: 12, bottom: 4, containLabel: true },
      tooltip: {
        trigger: "axis",
        ...tooltipStyle(colors),
        axisPointer: { type: kind === "line" ? "line" : "none" },
        // Returns an element: labels are data and must not be read as HTML.
        formatter: (items: { name: string; value: number }[]) => {
          const box = document.createElement("div");
          const value = document.createElement("strong");
          value.textContent = format(items[0].value);
          const name = document.createElement("div");
          name.textContent = items[0].name;
          box.append(value, name);
          return box;
        },
      },
      xAxis: {
        type: "category",
        data: points.map((p) => p.label),
        boundaryGap: kind === "bar",
        axisTick: { show: false },
        axisLine: { lineStyle: { color: colors.grid } },
        axisLabel: { color: colors.muted, hideOverlap: true },
      },
      yAxis: {
        type: "value",
        minInterval: 1,
        splitNumber: 3,
        axisLabel: { color: colors.muted, formatter: format },
        splitLine: { lineStyle: { color: colors.grid } },
      },
      series: [
        kind === "line"
          ? {
              type: "line",
              data: points.map((p) => p.value),
              showSymbol: false,
              symbol: "circle",
              symbolSize: 8,
              lineStyle: { width: 2, color: colors.series },
              itemStyle: {
                color: colors.series,
                borderColor: colors.surface,
                borderWidth: 2,
              },
              areaStyle: { color: colors.series, opacity: 0.1 },
            }
          : {
              type: "bar",
              data: points.map((p) => p.value),
              barMaxWidth: 24,
              barCategoryGap: "30%",
              itemStyle: { color: colors.series, borderRadius: [4, 4, 0, 0] },
            },
      ],
    }),
    [points, kind, format, colors],
  );

  return (
    <Card
      title={title}
      action={
        hasData && (
          <IconButton
            label={table ? "Show as chart" : "Show as table"}
            className="-my-2"
            onClick={() => setTable(!table)}
          >
            {table ? <TrendingUp className="size-4" /> : <Table2 className="size-4" />}
          </IconButton>
        )
      }
    >
      {total !== undefined && hasData && (
        <p className="-mt-2 mb-2 text-2xl font-semibold tracking-tight">{total}</p>
      )}
      {!hasData ? (
        <p className="flex h-44 items-center text-sm text-muted">{empty}</p>
      ) : table ? (
        <div className="h-44 overflow-y-auto">
          <table className="w-full text-sm">
            <tbody className="divide-y">
              {points
                .filter((p) => p.value > 0)
                .map((p) => (
                  <tr key={p.label}>
                    <th scope="row" className="py-1.5 text-left font-normal text-muted">
                      {p.label}
                    </th>
                    <td className="py-1.5 text-right tabular-nums">{format(p.value)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Suspense fallback={<Skeleton className="h-44 bg-line/40" />}>
          <EChart option={option} label={`${title}, chart`} className="h-44" />
        </Suspense>
      )}
    </Card>
  );
}
