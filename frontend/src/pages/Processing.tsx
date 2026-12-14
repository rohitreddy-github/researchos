import { CheckCircle2, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { PaperStatusBadge } from "@/components/Status";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { PageHeader, Progress } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { formatDuration, plural, timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { isProcessing, useAction, useJobs } from "@/lib/queries";
import type { Job } from "@/lib/types";

export default function Processing() {
  useTitle("Processing");
  const jobs = useJobs();
  const retryAll = useAction(() => api.post("/papers/retry-failed"), {
    touches: ["papers"],
    success: "Failed papers are processed again",
  });
  const failed = jobs.data?.filter((j) => j.status === "Failed").length ?? 0;
  const running = jobs.data?.filter((j) => isProcessing(j.status)).length ?? 0;

  return (
    <>
      <PageHeader
        title="Processing"
        description={
          running
            ? `${plural(running, "paper")} in progress. This page updates by itself.`
            : "Each paper is read, split into passages, indexed for search and analysed."
        }
        actions={
          failed > 0 && (
            <Button busy={retryAll.isPending} onClick={() => retryAll.mutate()}>
              <RefreshCw aria-hidden className="size-4" /> Retry{" "}
              {plural(failed, "failed paper")}
            </Button>
          )
        }
      />
      <Loaded query={jobs}>
        {(items) =>
          items.length ? (
            <ul className="divide-y border-y">
              {items.map((job) => (
                <JobRow key={job.job_id} job={job} />
              ))}
            </ul>
          ) : (
            <EmptyState icon={CheckCircle2} title="Nothing has been processed yet">
              Papers appear here as soon as you upload them.
            </EmptyState>
          )
        }
      </Loaded>
    </>
  );
}

function outcome(job: Job): string {
  if (isProcessing(job.status)) return job.stage ?? job.status;
  const when = timeAgo(job.finished_at ?? job.created_at);
  if (job.status === "Failed") {
    return `Failed ${when} after ${plural(job.attempts, "attempt")}`;
  }
  let text = `Finished ${when}`;
  if (job.started_at && job.finished_at) {
    const seconds = (Date.parse(job.finished_at) - Date.parse(job.started_at)) / 1000;
    text += ` in ${formatDuration(Math.max(seconds, 1))}`;
  }
  if (job.chunk_count) text += `, ${plural(job.chunk_count, "passage")} indexed`;
  return text;
}

function JobRow({ job }: { job: Job }) {
  const retry = useAction(() => api.post("/papers/reprocess", { paper_id: job.paper_id }), {
    touches: ["papers"],
  });
  return (
    <li className="py-4">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 flex-1 basis-64">
          <Link
            to={`/papers/${job.paper_id}`}
            className="font-semibold hover:text-primary-text"
          >
            {job.title}
          </Link>
          <p className="mt-0.5 text-sm text-muted">{outcome(job)}</p>
          {job.error && job.status === "Failed" && (
            <p className="mt-1 text-sm text-danger-text">{job.error}</p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <PaperStatusBadge status={job.status} />
          {job.status === "Failed" && (
            <Button size="sm" busy={retry.isPending} onClick={() => retry.mutate()}>
              Retry
            </Button>
          )}
        </div>
      </div>
      {isProcessing(job.status) && (
        <div className="mt-3">
          <Progress value={job.progress} label={`Progress of ${job.title}`} />
        </div>
      )}
    </li>
  );
}
