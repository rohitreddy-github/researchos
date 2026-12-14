import {
  BookmarkPlus,
  FolderPlus,
  MoreHorizontal,
  RefreshCw,
  Star,
  Trash2,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { byline, percent } from "@/lib/format";
import { useAction } from "@/lib/queries";
import type { Paper, RelatedPaper } from "@/lib/types";
import { AddToCollection } from "./AddToCollection";
import { PaperStatusBadge } from "./Status";
import { IconButton } from "./ui/Button";
import { ConfirmButton } from "./ui/Dialog";
import { Badge } from "./ui/Layout";
import { Menu, MenuItem, MenuSeparator } from "./ui/Menu";

export function FavoriteButton({ paper }: { paper: Pick<Paper, "id" | "is_favorite"> }) {
  const toggle = useAction(
    () => api.patch(`/papers/${paper.id}`, { is_favorite: !paper.is_favorite }),
    { touches: ["papers", "search"] },
  );
  return (
    <IconButton
      label={paper.is_favorite ? "Remove from favorites" : "Add to favorites"}
      aria-pressed={paper.is_favorite}
      onClick={() => toggle.mutate()}
    >
      <Star className={cn("size-4", paper.is_favorite && "fill-warning text-warning")} />
    </IconButton>
  );
}

/** Everything that can be done with one paper, wherever it is listed. */
export function PaperMenu({
  paper,
  onDeleted,
  extra,
}: {
  paper: Pick<Paper, "id" | "title">;
  onDeleted?: () => void;
  extra?: ReactNode;
}) {
  const [collecting, setCollecting] = useState(false);
  const reprocess = useAction(() => api.post("/papers/reprocess", { paper_id: paper.id }), {
    touches: ["papers"],
    success: "Processing started",
  });
  const readLater = useAction(() => api.post("/reading-list", { paper_id: paper.id }), {
    touches: ["reading-list"],
    success: "Added to your reading list",
  });
  const remove = useAction(() => api.delete(`/papers/${paper.id}`), {
    touches: ["papers", "dashboard", "collections", "search"],
    success: "Paper deleted",
    onSuccess: onDeleted,
  });

  return (
    <ConfirmButton
      title="Delete this paper?"
      description={`"${paper.title}" will be deleted with its PDF, its extracted knowledge and its search index. This cannot be undone.`}
      action="Delete paper"
      onConfirm={() => remove.mutate()}
      trigger={(confirm) => (
        <>
          <Menu
            trigger={
              <IconButton label={`Actions for ${paper.title}`}>
                <MoreHorizontal className="size-4" />
              </IconButton>
            }
          >
            {extra}
            <MenuItem onSelect={() => setCollecting(true)}>
              <FolderPlus /> Add to a collection
            </MenuItem>
            <MenuItem onSelect={() => readLater.mutate()}>
              <BookmarkPlus /> Add to reading list
            </MenuItem>
            {/* Also while it is processing: the server tells a lost job from a running one. */}
            <MenuItem onSelect={() => reprocess.mutate()}>
              <RefreshCw /> Process again
            </MenuItem>
            <MenuSeparator />
            <MenuItem danger onSelect={confirm}>
              <Trash2 /> Delete
            </MenuItem>
          </Menu>
          <AddToCollection
            paperIds={[paper.id]}
            open={collecting}
            onOpenChange={setCollecting}
          />
        </>
      )}
    />
  );
}

export function PaperRow({
  paper,
  selected,
  onSelect,
  menu,
}: {
  paper: Paper;
  selected?: boolean;
  onSelect?: (selected: boolean) => void;
  menu?: ReactNode;
}) {
  const venue = paper.journal ?? paper.conference;
  return (
    <li className="flex items-start gap-3 py-4">
      {onSelect && (
        <input
          type="checkbox"
          aria-label={`Select ${paper.title}`}
          className="mt-1.5 size-4 shrink-0 accent-primary"
          checked={selected}
          onChange={(e) => onSelect(e.target.checked)}
        />
      )}
      <div className="min-w-0 flex-1">
        <Link
          to={`/papers/${paper.id}`}
          className="font-semibold leading-snug [overflow-wrap:anywhere] hover:text-primary-text"
        >
          {paper.title}
        </Link>
        <p className="mt-0.5 text-sm text-muted">
          {byline(paper)}
          {venue && <span className="italic">, {venue}</span>}
        </p>
        {paper.processing_status === "Failed" && paper.processing_error && (
          <p className="mt-1 text-sm text-danger-text">{paper.processing_error}</p>
        )}
        <div className="mt-2 flex flex-wrap items-center gap-1.5 empty:hidden">
          <PaperStatusBadge status={paper.processing_status} />
          {paper.tags.map((tag) => (
            <Link key={tag} to={`/library?tag=${encodeURIComponent(tag)}`}>
              <Badge className="hover:text-ink">{tag}</Badge>
            </Link>
          ))}
        </div>
      </div>
      <div className="flex shrink-0 items-center">
        <FavoriteButton paper={paper} />
        {menu ?? <PaperMenu paper={paper} />}
      </div>
    </li>
  );
}

/** A paper found by similarity, with what it has in common with the current one. */
export function RelatedRow({ paper }: { paper: RelatedPaper }) {
  const shared = Object.values(paper.shared).flat().slice(0, 4);
  return (
    <li className="py-3">
      <Link
        to={`/papers/${paper.paper_id}`}
        className="font-medium hover:text-primary-text"
      >
        {paper.title}
      </Link>
      <p className="text-sm text-muted">
        {byline(paper)}, {percent(paper.similarity)} similar
      </p>
      {shared.length > 0 && (
        <p className="mt-1 text-sm text-muted">In common: {shared.join(", ")}</p>
      )}
    </li>
  );
}
