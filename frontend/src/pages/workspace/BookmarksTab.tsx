import { Bookmark as BookmarkIcon, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { PageLink } from "@/components/Evidence";
import { IconButton } from "@/components/ui/Button";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/queries";
import type { Bookmark } from "@/lib/types";

export function BookmarksTab() {
  const bookmarks = useApi<Bookmark[]>(["bookmarks"], "/bookmarks");
  const remove = useAction((id: string) => api.delete(`/bookmarks/${id}`), {
    touches: ["bookmarks"],
  });
  return (
    <Loaded query={bookmarks}>
      {(items) =>
        items.length ? (
          <ul className="divide-y">
            {items.map((item) => (
              <li key={item.id} className="flex items-center gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{item.label ?? item.paper_title}</p>
                  <p className="flex flex-wrap gap-x-3 text-sm text-muted">
                    <PageLink
                      paper={{ id: item.paper_id, title: item.paper_title }}
                      page={item.page}
                    />
                    {item.label && (
                      <Link to={`/papers/${item.paper_id}`} className="hover:underline">
                        {item.paper_title}
                      </Link>
                    )}
                    <span>{timeAgo(item.created_at)}</span>
                  </p>
                </div>
                <IconButton label="Delete bookmark" onClick={() => remove.mutate(item.id)}>
                  <Trash2 className="size-4" />
                </IconButton>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState icon={BookmarkIcon} title="No bookmarks yet">
            Mark a page of a paper in its Notes tab to come back to it.
          </EmptyState>
        )
      }
    </Loaded>
  );
}
