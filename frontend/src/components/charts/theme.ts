import { useTheme } from "@/lib/theme";

/** Checked for contrast and colour blindness against the card colour of each theme. */
const light = {
  series: "#2563eb",
  second: "#f47230",
  third: "#00b894",
  ink: "#18181b",
  muted: "#5f5f68",
  grid: "#e4e4e7",
  surface: "#f4f4f5",
  raised: "#ffffff",
};

const dark: typeof light = {
  series: "#3b82f6",
  second: "#e76624",
  third: "#00a888",
  ink: "#f4f4f5",
  muted: "#a6a6af",
  grid: "#303036",
  surface: "#18181b",
  raised: "#202024",
};

type ChartColors = typeof light;

export const useChartColors = (): ChartColors => (useTheme((s) => s.dark) ? dark : light);

export const tooltipStyle = (c: ChartColors) => ({
  backgroundColor: c.raised,
  borderColor: c.grid,
  borderWidth: 1,
  padding: [6, 10],
  textStyle: { color: c.ink, fontFamily: "Inter Variable, sans-serif", fontSize: 13 },
});

type Style = { symbol: string; color: (c: ChartColors) => string; filled: boolean };

/** Shape and colour together tell the kinds apart; three hues are the safe maximum. */
export const NODE_STYLES: Record<string, Style> = {
  paper: { symbol: "roundRect", color: (c) => c.ink, filled: true },
  library: { symbol: "roundRect", color: (c) => c.series, filled: true },
  external: { symbol: "circle", color: (c) => c.muted, filled: false },
  topic: { symbol: "circle", color: (c) => c.series, filled: true },
  method: { symbol: "diamond", color: (c) => c.second, filled: true },
  dataset: { symbol: "triangle", color: (c) => c.third, filled: true },
  author: { symbol: "circle", color: (c) => c.muted, filled: false },
  organization: { symbol: "diamond", color: (c) => c.muted, filled: false },
  venue: { symbol: "triangle", color: (c) => c.muted, filled: false },
};
