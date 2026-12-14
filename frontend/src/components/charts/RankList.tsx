import { Link } from "react-router-dom";
import { formatNumber } from "@/lib/format";

interface RankRow {
  name: string;
  value: number;
  /** Where the row leads to. */
  to?: string;
  /** Replaces the plain number. */
  text?: string;
}

/** Ranked values as labelled bars. It is a list, so it can be read without the bars. */
export function RankList({ rows, empty }: { rows: RankRow[]; empty: string }) {
  if (!rows.length) return <p className="py-6 text-sm text-muted">{empty}</p>;
  const highest = Math.max(...rows.map((r) => r.value), 1);
  return (
    <ol className="space-y-3">
      {rows.map((row) => (
        <li key={row.name}>
          <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
            {row.to ? (
              <Link to={row.to} className="min-w-0 truncate hover:underline">
                {row.name}
              </Link>
            ) : (
              <span className="min-w-0 truncate">{row.name}</span>
            )}
            <span className="shrink-0 tabular-nums text-muted">
              {row.text ?? formatNumber(row.value)}
            </span>
          </div>
          <div
            aria-hidden
            className="h-1.5 rounded-r bg-primary dark:bg-primary-strong"
            style={{ width: `${Math.max((100 * row.value) / highest, 1)}%` }}
          />
        </li>
      ))}
    </ol>
  );
}
