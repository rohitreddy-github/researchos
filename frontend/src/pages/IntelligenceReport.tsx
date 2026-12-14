import { ArrowDownRight, ArrowUpRight, Sparkle } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { RankList } from "@/components/charts/RankList";
import { EvidenceList } from "@/components/EvidenceList";
import { LevelBadge, ModeBadge } from "@/components/Status";
import { Loaded, SkeletonList, Spinner } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { Badge, Card, PageHeader, Tabs } from "@/components/ui/Layout";
import { formatDate, percent, plural } from "@/lib/format";
import { GAP_TYPES } from "@/lib/gaps";
import { useTitle } from "@/lib/hooks";
import { isRunning, useApi } from "@/lib/queries";
import type { Gap, GapAnalysis, GapEvidence, GapReport, Theme } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

export default function IntelligenceReport() {
  const { id = "" } = useParams();
  const report = useApi<GapReport>(["gap-reports", id], `/research-gap/${id}`, {
    refetchInterval: (data) => (data && isRunning(data.status) ? 2000 : false),
  });
  useTitle(report.data?.title ?? "Analysis");
  return (
    <Loaded query={report} skeleton={<SkeletonList rows={5} className="h-28" />}>
      {(data) => <Report report={data} />}
    </Loaded>
  );
}

function Report({ report }: { report: GapReport }) {
  const [url, setUrl] = useUrlState();
  const { analysis } = report;
  return (
    <>
      <PageHeader
        title={report.title}
        description={
          <div className="flex flex-wrap items-center gap-3">
            <span>
              {analysis && `${plural(analysis.paper_count, "paper")}, `}
              {formatDate(report.created_at)}
            </span>
            <ModeBadge mode={report.mode} />
          </div>
        }
      />
      {isRunning(report.status) && (
        <p
          role="status"
          className="flex items-center gap-3 rounded-xl bg-primary-soft px-5 py-3 text-sm text-primary-text"
        >
          <Spinner className="size-4" />
          {report.stage ?? "Working"}. You can leave this page; it continues in the
          background.
        </p>
      )}
      {report.status === "failed" && (
        <p
          role="alert"
          className="rounded-xl bg-danger/10 px-5 py-3 text-sm text-danger-text"
        >
          {report.error ?? "The analysis failed."}
        </p>
      )}
      {analysis && (
        <Tabs
          value={url.tab ?? "gaps"}
          onChange={(tab) => setUrl({ tab: tab === "gaps" ? null : tab })}
          tabs={[
            {
              id: "gaps",
              label: `Research gaps (${report.gaps.length})`,
              content: <Gaps gaps={report.gaps} />,
            },
            { id: "trends", label: "Trends", content: <Trends analysis={analysis} /> },
            {
              id: "contradictions",
              label: `Contradictions (${analysis.contradictions.length})`,
              content: <Contradictions analysis={analysis} />,
            },
            {
              id: "coverage",
              label: "Methods and data",
              content: <Coverage analysis={analysis} />,
            },
            { id: "limits", label: "Limitations", content: <Limits analysis={analysis} /> },
          ]}
        />
      )}
    </>
  );
}

function Gaps({ gaps }: { gaps: Gap[] }) {
  const [kind, setKind] = useState("");
  const kinds = [...new Set(gaps.map((g) => g.gap_type))];
  if (!gaps.length) {
    return (
      <p className="max-w-2xl text-muted">
        No gap is supported by enough evidence in these papers. Add more papers on the same
        subject and run the analysis again.
      </p>
    );
  }
  return (
    <>
      {kinds.length > 1 && (
        <Select
          aria-label="Kind of gap"
          className="mb-2"
          value={kind}
          onChange={(e) => setKind(e.target.value)}
        >
          <option value="">All kinds</option>
          {kinds.map((k) => (
            <option key={k} value={k}>
              {GAP_TYPES[k] ?? k}
            </option>
          ))}
        </Select>
      )}
      <ul className="divide-y">
        {gaps
          .filter((gap) => !kind || gap.gap_type === kind)
          .map((gap) => (
            <li key={gap.id} className="max-w-3xl py-5">
              <Link
                to={`/intelligence/gaps/${gap.id}`}
                className="text-[17px] font-semibold leading-snug hover:text-primary-text"
              >
                {gap.title}
              </Link>
              <p className="mt-1 leading-relaxed">{gap.description}</p>
              <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                <Badge>{GAP_TYPES[gap.gap_type] ?? gap.gap_type}</Badge>
                <LevelBadge name="novelty" level={gap.novelty} />
                <Badge>{percent(gap.confidence)} confidence</Badge>
                <span className="ml-1 text-[13px] text-muted">
                  From {plural(gap.paper_ids.length, "paper")}
                </span>
              </div>
            </li>
          ))}
      </ul>
    </>
  );
}

const DIRECTIONS = {
  emerging: { icon: Sparkle, label: "New", tone: "primary" },
  growing: { icon: ArrowUpRight, label: "Growing", tone: "success" },
  declining: { icon: ArrowDownRight, label: "Declining", tone: "warning" },
} as const;

function Trends({ analysis }: { analysis: GapAnalysis }) {
  return (
    <div className="space-y-8">
      <section>
        <h2 className="mb-1 text-lg">What is changing</h2>
        {analysis.trends.length ? (
          <div className="overflow-x-auto">
            <table className="w-full max-w-3xl text-sm">
              <thead className="text-left text-muted">
                <tr className="border-b">
                  <th scope="col" className="py-2 pr-4 font-medium">
                    Name
                  </th>
                  <th scope="col" className="py-2 pr-4 font-medium">
                    Direction
                  </th>
                  <th scope="col" className="py-2 font-medium">
                    Papers by year
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {analysis.trends.map((trend) => {
                  const { icon: Icon, label, tone } = DIRECTIONS[trend.direction];
                  return (
                    <tr key={`${trend.kind}-${trend.name}`}>
                      <th scope="row" className="py-2.5 pr-4 text-left font-medium">
                        {trend.name}
                      </th>
                      <td className="py-2.5 pr-4">
                        <Badge tone={tone}>
                          <Icon aria-hidden /> {label}
                        </Badge>
                      </td>
                      <td className="py-2.5">
                        <YearBars byYear={trend.by_year} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="max-w-2xl text-muted">
            The papers cover too few years to show a trend.
          </p>
        )}
      </section>
      <section>
        <h2 className="mb-3 text-lg">Themes</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          {analysis.clusters.map((cluster) => (
            <Card key={cluster.label} title={cluster.label}>
              <p className="text-sm text-muted">{cluster.keywords.join(", ")}</p>
              <p className="mt-2 text-sm">{plural(cluster.paper_ids.length, "paper")}</p>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}

/** One small column for each year, with the count above and the year below. */
function YearBars({ byYear }: { byYear: Record<string, number> }) {
  const years = Object.entries(byYear).sort(([a], [b]) => a.localeCompare(b));
  const highest = Math.max(...years.map(([, count]) => count), 1);
  return (
    <ol className="flex items-end gap-2.5">
      {years.map(([year, count]) => (
        <li key={year} className="w-9 text-center text-xs tabular-nums text-muted">
          <span className="text-ink">{count}</span>
          <span
            aria-hidden
            className="mx-auto my-0.5 block w-4 rounded-t bg-primary dark:bg-primary-strong"
            style={{ height: `${Math.max((22 * count) / highest, 2)}px` }}
          />
          {year}
        </li>
      ))}
    </ol>
  );
}

function Contradictions({ analysis }: { analysis: GapAnalysis }) {
  if (!analysis.contradictions.length) {
    return (
      <p className="max-w-2xl text-muted">
        No two papers report opposite results for the same pair of methods.
      </p>
    );
  }
  return (
    <div className="space-y-8">
      {analysis.contradictions.map((c) => (
        <section key={`${c.first}-${c.second}`}>
          <h2 className="mb-3 text-lg">
            {c.first} or {c.second}: the papers disagree
          </h2>
          <div className="grid gap-x-10 gap-y-5 md:grid-cols-2">
            <Side title={`${c.first} is better`} evidence={c.first_better} />
            <Side title={`${c.second} is better`} evidence={c.second_better} />
          </div>
        </section>
      ))}
    </div>
  );
}

function Side({ title, evidence }: { title: string; evidence: GapEvidence[] }) {
  return (
    <div>
      <h3 className="mb-2 text-[15px]">{title}</h3>
      <EvidenceList evidence={evidence} />
    </div>
  );
}

function Coverage({ analysis }: { analysis: GapAnalysis }) {
  const groups = useMemo(
    () =>
      (["methods", "datasets", "metrics"] as const).map((key) => ({
        key,
        rows: analysis.coverage[key].slice(0, 12).map((row) => ({
          name: row.name,
          value: row.count,
          text: `${row.count} (${percent(row.share)})`,
        })),
      })),
    [analysis],
  );
  const titles = { methods: "Methods", datasets: "Datasets", metrics: "Metrics" };
  return (
    <div className="space-y-8">
      <div className="grid gap-4 md:grid-cols-3">
        {groups.map(({ key, rows }) => (
          <Card key={key} title={`${titles[key]}, by number of papers`}>
            <RankList rows={rows} empty="None found in these papers." />
          </Card>
        ))}
      </div>
      <section>
        <h2 className="mb-1 text-lg">Common on their own, never together</h2>
        {analysis.missing_pairs.length ? (
          <ul className="max-w-3xl divide-y">
            {analysis.missing_pairs.map((pair) => (
              <li key={`${pair.left}-${pair.right}`} className="py-2.5">
                <span className="font-medium">{pair.left}</span> with{" "}
                <span className="font-medium">{pair.right}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted">
            Every common method has been used with every common dataset, or there are too
            few papers to tell.
          </p>
        )}
      </section>
    </div>
  );
}

function Limits({ analysis }: { analysis: GapAnalysis }) {
  return (
    <div className="grid gap-x-10 gap-y-8 lg:grid-cols-2">
      <Themes
        title="Limitations that authors report"
        themes={analysis.limitation_themes}
        empty="No limitation is mentioned by more than one paper."
      />
      <Themes
        title="Future work that authors suggest"
        themes={analysis.future_themes}
        empty="No suggestion for future work is shared by more than one paper."
      />
    </div>
  );
}

function Themes({
  title,
  themes,
  empty,
}: {
  title: string;
  themes: Theme[];
  empty: string;
}) {
  return (
    <section>
      <h2 className="mb-1 text-lg">{title}</h2>
      {themes.length === 0 && <p className="text-muted">{empty}</p>}
      <ul className="divide-y">
        {themes.map((theme) => (
          <li key={theme.name}>
            <details>
              <summary className="cursor-pointer py-3 marker:text-muted">
                <span className="font-medium">{theme.name}</span>
                <span className="ml-2 text-sm text-muted">
                  {plural(theme.paper_count, "paper")}
                </span>
              </summary>
              <div className="animate-appear pb-4 pl-4">
                <EvidenceList evidence={theme.evidence} />
              </div>
            </details>
          </li>
        ))}
      </ul>
    </section>
  );
}
