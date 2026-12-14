import { BookOpenText, Pencil } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { FavoriteButton, PaperMenu } from "@/components/PaperRow";
import { PaperStatusBadge } from "@/components/Status";
import { Button } from "@/components/ui/Button";
import { Loaded, Skeleton, SkeletonList } from "@/components/ui/Feedback";
import { PageHeader, Tabs } from "@/components/ui/Layout";
import { MenuItem } from "@/components/ui/Menu";
import { api } from "@/lib/api";
import { useTitle } from "@/lib/hooks";
import { usePdf } from "@/lib/pdf";
import { isProcessing, useAction, useApi, usePaper } from "@/lib/queries";
import type { Knowledge, PaperDetail } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";
import { EditPaper } from "./paper/EditPaper";
import { KnowledgeTab } from "./paper/KnowledgeTab";
import { MetadataPanel } from "./paper/MetadataPanel";
import { NotesTab } from "./paper/NotesTab";
import { OverviewTab } from "./paper/OverviewTab";
import { PaperChat } from "./paper/PaperChat";
import { ReferencesTab } from "./paper/ReferencesTab";
import { SummaryTab } from "./paper/SummaryTab";

export default function PaperDetails() {
  const { id = "" } = useParams();
  const paper = usePaper(id);
  useTitle(paper.data?.title ?? "Paper");
  return (
    <Loaded
      query={paper}
      skeleton={
        <>
          <Skeleton className="mb-8 h-16" />
          <SkeletonList rows={4} />
        </>
      }
    >
      {(data) => <Details key={data.id} paper={data} />}
    </Loaded>
  );
}

function Details({ paper }: { paper: PaperDetail }) {
  const navigate = useNavigate();
  const [url, setUrl] = useUrlState();
  const [editing, setEditing] = useState(false);
  const showPdf = usePdf((s) => s.show);
  const ready = paper.processing_status === "Ready";
  const knowledge = useApi<Knowledge>(
    ["papers", "knowledge", paper.id],
    `/papers/${paper.id}/knowledge`,
    { enabled: ready },
  );

  return (
    <>
      <PageHeader
        title={paper.title}
        description={paper.authors ?? "Unknown authors"}
        actions={
          <>
            <Button variant="primary" onClick={() => showPdf(paper)}>
              <BookOpenText aria-hidden className="size-4" /> Read PDF
            </Button>
            <AddToProject type="paper" id={paper.id} size="md" />
            <FavoriteButton paper={paper} />
            <PaperMenu
              paper={paper}
              onDeleted={() => void navigate("/library", { replace: true })}
              extra={
                <MenuItem onSelect={() => setEditing(true)}>
                  <Pencil /> Edit details
                </MenuItem>
              }
            />
          </>
        }
      />
      <EditPaper
        key={paper.updated_at}
        paper={paper}
        open={editing}
        onOpenChange={setEditing}
      />
      {!ready && <NotReady paper={paper} />}

      <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_16rem]">
        <div className="min-w-0">
          <Tabs
            value={url.tab ?? "overview"}
            onChange={(tab) => setUrl({ tab: tab === "overview" ? null : tab })}
            tabs={[
              {
                id: "overview",
                label: "Overview",
                content: <OverviewTab paper={paper} knowledge={knowledge} />,
              },
              {
                id: "summary",
                label: "Summary",
                content: <SummaryTab paper={paper} knowledge={knowledge} />,
              },
              { id: "chat", label: "AI chat", content: <PaperChat paper={paper} /> },
              {
                id: "knowledge",
                label: "Knowledge",
                content: <KnowledgeTab paper={paper} knowledge={knowledge} />,
              },
              { id: "notes", label: "Notes", content: <NotesTab paper={paper} /> },
              {
                id: "references",
                label: "References",
                content: <ReferencesTab paper={paper} />,
              },
            ]}
          />
        </div>
        <MetadataPanel paper={paper} onEdit={() => setEditing(true)} />
      </div>
    </>
  );
}

function NotReady({ paper }: { paper: PaperDetail }) {
  const retry = useAction(() => api.post("/papers/reprocess", { paper_id: paper.id }), {
    touches: ["papers"],
  });
  if (isProcessing(paper.processing_status)) {
    return (
      <div className="mb-6 flex items-center gap-3 rounded-xl bg-primary-soft px-5 py-3 text-sm text-primary-text">
        <PaperStatusBadge status={paper.processing_status} />
        The paper is being processed. Its summary, knowledge and answers appear here when it
        is done.
      </div>
    );
  }
  return (
    <div
      role="alert"
      className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-danger/10 px-5 py-3 text-sm text-danger-text"
    >
      <span>{paper.processing_error ?? "This paper could not be processed."}</span>
      <Button size="sm" busy={retry.isPending} onClick={() => retry.mutate()}>
        Process again
      </Button>
    </div>
  );
}
