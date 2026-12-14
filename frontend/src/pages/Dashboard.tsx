import { BookOpen } from "lucide-react";
import { useMemo, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { toPoints } from "@/components/charts/points";
import { RankList } from "@/components/charts/RankList";
import { SeriesChart } from "@/components/charts/SeriesChart";
import { PaperStatusBadge, RunStatusBadge } from "@/components/Status";
import { SuggestedReading } from "@/components/SuggestedReading";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded, Skeleton } from "@/components/ui/Feedback";
import { Card, PageHeader } from "@/components/ui/Layout";
import { byline, formatDuration, formatNumber, plural, timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useApi, useMe } from "@/lib/queries";
import type { Dashboard as DashboardData } from "@/lib/types";
import { useUploads } from "@/lib/uploads";

export default function Dashboard() {
  useTitle("Dashboard");
  const me = useMe();
  const dashboard = useApi<DashboardData>(["dashboard"], "/dashboard");
  const name = me.data?.full_name?.split(" ")[0];
  return (
    <>
      <PageHeader title={name ? `Welcome, ${name}` : "Dashboard"} />
      <Loaded query={dashboard} skeleton={<DashboardSkeleton />}>
        {(data) => (data.stats.papers ? <Overview data={data} /> : <FirstSteps />)}
      </Loaded>
    </>
  );
}

const DashboardSkeleton = () => (
  <div role="status" aria-label="Loading" className="space-y-4">
    <Skeleton className="h-24" />
    <div className="grid gap-4 lg:grid-cols-3">
      {[0, 1, 2].map((i) => (
        <Skeleton key={i} className="h-60" />
      ))}
    </div>
    <Skeleton className="h-72" />
  </div>
);

function FirstSteps() {
  const openUpload = useUploads((s) => s.setOpen);
  return (
    <EmptyState
      icon={BookOpen}
      title="Start with a few papers"
      action={
        <Button variant="primary" onClick={() => openUpload(true)}>
          Upload papers
        </Button>
      }
    >
      Upload the PDFs you are working with. With two or more you can also compare them,
      draft a literature review and look for research gaps.
    </EmptyState>
  );
}

const sum = (points: { value: number }[]) => points.reduce((t, p) => t + p.value, 0);

function Overview({ data }: { data: DashboardData }) {
  const { stats, activity } = data;
  const uploads = useMemo(() => toPoints(activity.uploads), [activity]);
  const reading = useMemo(() => toPoints(activity.reading_seconds), [activity]);
  const queries = useMemo(() => toPoints(activity.ai_queries), [activity]);

  return (
    <div className="space-y-4">
      <dl className="grid grid-cols-2 gap-x-6 gap-y-5 rounded-xl bg-card p-5 sm:grid-cols-3 lg:grid-cols-6">
        <Stat label="Papers" value={stats.papers} to="/library" />
        <Stat label="Questions asked" value={stats.ai_queries} to="/chat" />
        <Stat label="Collections" value={stats.collections} to="/collections" />
        <Stat label="Literature reviews" value={stats.reviews} to="/reviews" />
        <Stat label="Research gaps" value={stats.research_gaps} to="/intelligence" />
        <Stat label="Projects" value={stats.projects} to="/workspace" />
      </dl>
      {stats.papers_failed > 0 && (
        <p className="rounded-xl bg-danger/10 px-5 py-3 text-sm text-danger-text">
          {plural(stats.papers_failed, "paper")} could not be processed.{" "}
          <Link to="/processing" className="font-medium underline">
            See what went wrong
          </Link>
        </p>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <SeriesChart
          title="Reading time, last 30 days"
          kind="line"
          points={reading}
          total={formatDuration(sum(reading))}
          format={formatDuration}
          empty="Open a PDF to start counting."
        />
        <SeriesChart
          title="Uploads, last 30 days"
          kind="bar"
          points={uploads}
          total={formatNumber(sum(uploads))}
          empty="No uploads in the last 30 days."
        />
        <SeriesChart
          title="Questions, last 30 days"
          kind="bar"
          points={queries}
          total={formatNumber(sum(queries))}
          empty="Ask the AI assistant a question."
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
        <RecentList
          title="Recent papers"
          all="/library"
          rows={data.recent_papers.map((p) => ({
            id: p.id,
            to: `/papers/${p.id}`,
            title: p.title,
            detail: byline(p),
            extra: <PaperStatusBadge status={p.processing_status} />,
          }))}
        />
        <Card title="Topics in your library">
          <RankList
            empty="Topics appear once papers are processed."
            rows={data.topics.map((t) => ({
              name: t.name,
              value: t.count,
              to: `/library?topic=${encodeURIComponent(t.name)}`,
            }))}
          />
        </Card>
        <div className="grid gap-4 sm:grid-cols-2">
          <RecentList
            title="Recent conversations"
            all="/chat"
            empty="You have not asked anything yet."
            rows={data.recent_chats.map((c) => ({
              id: c.id,
              to: `/chat/${c.id}`,
              title: c.title ?? "Untitled conversation",
              detail: timeAgo(c.created_at),
            }))}
          />
          <RecentList
            title="Recent reviews"
            all="/reviews"
            empty="No literature reviews yet."
            rows={data.recent_reviews.map((r) => ({
              id: r.id,
              to: `/reviews/${r.id}`,
              title: r.title ?? "Literature review",
              detail: timeAgo(r.created_at),
              extra: <RunStatusBadge status={r.status} />,
            }))}
          />
        </div>
        <Card title="Often cited, not in your library">
          <SuggestedReading works={data.insights.suggested_reading} />
        </Card>
      </div>
    </div>
  );
}

function Stat({ label, value, to }: { label: string; value: number; to: string }) {
  return (
    <div className="relative flex flex-col-reverse justify-end">
      <dt className="text-sm text-muted">
        <Link to={to} className="after:absolute after:inset-0 hover:text-ink">
          {label}
        </Link>
      </dt>
      <dd className="text-3xl font-semibold tracking-tight">{formatNumber(value)}</dd>
    </div>
  );
}

function RecentList({
  title,
  all,
  rows,
  empty,
}: {
  title: string;
  all: string;
  empty?: string;
  rows: { id: string; to: string; title: string; detail: string; extra?: ReactNode }[];
}) {
  return (
    <Card
      title={title}
      action={
        rows.length > 0 && (
          <Link to={all} className="text-sm text-primary-text hover:underline">
            Show all
          </Link>
        )
      }
    >
      {rows.length ? (
        <ul className="-my-2 divide-y">
          {rows.map((row) => (
            <li key={row.id} className="flex items-start justify-between gap-3 py-2.5">
              <div className="min-w-0">
                <Link
                  to={row.to}
                  className="line-clamp-2 text-sm font-medium hover:text-primary-text"
                >
                  {row.title}
                </Link>
                <p className="truncate text-[13px] text-muted">{row.detail}</p>
              </div>
              {row.extra}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted">{empty}</p>
      )}
    </Card>
  );
}
