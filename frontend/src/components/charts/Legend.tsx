import { NODE_STYLES, useChartColors } from "./theme";

const SHAPES: Record<string, string> = {
  roundRect: "M2 4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z",
  circle: "M8 2a6 6 0 1 1 0 12A6 6 0 0 1 8 2z",
  diamond: "M8 1l7 7-7 7-7-7z",
  triangle: "M8 2l7 12H1z",
};

export function NodeSymbol({ type }: { type: string }) {
  const colors = useChartColors();
  const style = NODE_STYLES[type] ?? NODE_STYLES.author;
  const color = style.color(colors);
  return (
    <svg aria-hidden viewBox="0 0 16 16" className="size-3 shrink-0">
      <path
        d={SHAPES[style.symbol]}
        fill={style.filled ? color : "none"}
        stroke={color}
        strokeWidth={style.filled ? 0 : 2}
      />
    </svg>
  );
}
