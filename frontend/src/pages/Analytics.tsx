import { useMemo } from "react";
import { toPoints } from "@/components/charts/points";
import { RankList } from "@/components/charts/RankList";
import { SeriesChart } from "@/components/charts/SeriesChart";
import { SuggestedReading } from "@/components/SuggestedReading";
import { Loaded, Skeleton } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { Card, PageHeader } from "@/components/ui/Layout";
import { formatDuration, formatNumber } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useApi } from "@/lib/queries";
import type { Analytics as AnalyticsData, DayValue, NameCount } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const PERIODS = [
  ["7", "Last 7 days"],
  ["30", "Last 30 days"],
  ["90", "Last 90 days"],
  ["365", "Last year"],
];

const FEATURES: Record<string, string> = {
  chat: "Questions",
  compare: "Comparisons",
  review: "Literature reviews",
  gap: "Research gaps",
  extraction: "Reading papers",
};

export default function Analytics() {
  useTitle("Analytics");
  const [url, setUrl] = useUrlState();
  const days = url.days ?? "30";
  const analytics = useApi<AnalyticsData>(["dashboard", "analytics"], "/analytics", {
    params: { days },
    keepPrevious: true,
  });
  return (
    <>
      <PageHeader
        title="Analytics"
        description="How you use your library, and what is in it."
        actions={
          <Select
            aria-label="Period"
            value={days}
            onChange={(e) => setUrl({ days: e.target.value })}
          >
            {PERIODS.map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </Select>
        }
      />
      <Loaded query={analytics} skeleton={<Skeleton className="h-96" />}>
        {(data) => <Charts data={data} />}
      </Loaded>
    </>
  );
}

const sum = (points: DayValue[]) => points.reduce((total, p) => total + p.value, 0);

function Charts({ data }: { data: AnalyticsData }) {
  const series = useMemo(
    () => ({
      reading: toPoints(data.reading_seconds),
      uploads: toPoints(data.uploads),
      queries: toPoints(data.ai_queries),
      years: data.publication_years.map((y) => ({ label: y.name, value: y.count })),
    }),
    [data],
  );
  const ranks = (rows: NameCount[], to: (name: string) => string) =>
    rows.map((r) => ({
      name: r.name,
      value: r.count,
      to: to(encodeURIComponent(r.name)),
    }));

  return (
    <div className="space-y-10">
      <section>
        <h2 className="mb-3 text-lg">Your activity</h2>
        <div className="grid gap-4 lg:grid-cols-3">
          <SeriesChart
            title="Reading time"
            kind="line"
            points={series.reading}
            total={formatDuration(sum(data.reading_seconds))}
            format={formatDuration}
            empty="Open a PDF to start counting."
          />
          <SeriesChart
            title="Questions asked"
            kind="bar"
            points={series.queries}
            total={formatNumber(sum(data.ai_queries))}
            empty="No questions in this period."
          />
          <SeriesChart
            title="Papers uploaded"
            kind="bar"
            points={series.uploads}
            total={formatNumber(sum(data.uploads))}
            empty="No uploads in this period."
          />
          <Card title="Most read papers">
            <RankList
              empty="Reading time is counted while a PDF is open."
              rows={data.most_read.map((p) => ({
                name: p.title,
                value: p.seconds,
                text: formatDuration(p.seconds),
                to: `/papers/${p.paper_id}`,
              }))}
            />
          </Card>
          <Card title="AI requests" className="lg:col-span-2">
            <AiUsage rows={data.ai_usage} />
          </Card>
        </div>
      </section>

      <section>
        <h2 className="mb-3 text-lg">Your library</h2>
        <div className="grid gap-4 lg:grid-cols-3">
          <SeriesChart
            title="Papers by publication year"
            kind="bar"
            points={series.years}
            empty="No publication years known yet."
          />
          <Card title="Topics">
            <RankList
              empty="Topics appear once papers are processed."
              rows={ranks(data.topics, (name) => `/library?topic=${name}`)}
            />
          </Card>
          <Card title="Authors">
            <RankList
              empty="No authors known yet."
              rows={ranks(data.authors, (name) => `/library?author=${name}`)}
            />
          </Card>
          <Card title="Methods">
            <RankList
              empty="No methods found yet."
              rows={ranks(data.methods, (name) => `/search?q=${name}`)}
            />
          </Card>
          <Card title="Datasets">
            <RankList
              empty="No datasets found yet."
              rows={ranks(data.datasets, (name) => `/search?q=${name}`)}
            />
          </Card>
          <Card title="Often cited, not in your library">
            <SuggestedReading works={data.insights.suggested_reading} />
          </Card>
        </div>
      </section>
    </div>
  );
}

function AiUsage({ rows }: { rows: AnalyticsData["ai_usage"] }) {
  if (!rows.length) {
    return (
      <p className="py-6 text-sm text-muted">
        Requests to the AI model are counted here. Without a model, answers are quoted from
        your papers directly.
      </p>
    );
  }
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-muted">
        <tr className="border-b">
          <th scope="col" className="py-2 font-medium">
            Used for
          </th>
          <th scope="col" className="py-2 text-right font-medium">
            Requests
          </th>
          <th scope="col" className="py-2 text-right font-medium">
            Average time
          </th>
          <th scope="col" className="py-2 text-right font-medium">
            Failed
          </th>
        </tr>
      </thead>
      <tbody className="divide-y tabular-nums">
        {rows.map((row) => (
          <tr key={row.feature}>
            <th scope="row" className="py-2 text-left font-normal">
              {FEATURES[row.feature] ?? row.feature}
            </th>
            <td className="py-2 text-right">{formatNumber(row.requests)}</td>
            <td className="py-2 text-right">{(row.avg_latency_ms / 1000).toFixed(1)} s</td>
            <td className="py-2 text-right">{formatNumber(row.failures)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
