import { BookOpen, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { IconButton } from "@/components/ui/Button";
import { buttonClass } from "@/components/ui/buttonClass";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { byline } from "@/lib/format";
import { useAction, useApi } from "@/lib/queries";
import type { ReadingItem } from "@/lib/types";

const STATUS = { to_read: "To read", reading: "Reading", done: "Done" } as const;

export function ReadingTab() {
  const list = useApi<ReadingItem[]>(["reading-list"], "/reading-list");
  const touches = ["reading-list"];
  const move = useAction(
    ({ id, status }: { id: string; status: string }) =>
      api.patch(`/reading-list/${id}`, { status }),
    { touches },
  );
  const remove = useAction((id: string) => api.delete(`/reading-list/${id}`), { touches });
  return (
    <Loaded query={list}>
      {(items) =>
        items.length ? (
          <div className="space-y-8">
            {(["reading", "to_read", "done"] as const).map((status) => {
              const group = items.filter((item) => item.status === status);
              if (!group.length) return null;
              return (
                <section key={status}>
                  <h2 className="mb-1 text-lg">{STATUS[status]}</h2>
                  <ul className="divide-y">
                    {group.map((item) => (
                      <li key={item.id} className="flex items-center gap-2 py-3">
                        <div className="min-w-0 flex-1">
                          <Link
                            to={`/papers/${item.paper_id}`}
                            className="font-medium hover:text-primary-text"
                          >
                            {item.paper_title}
                          </Link>
                          <p className="text-sm text-muted">
                            {byline({ authors: item.paper_authors, year: item.paper_year })}
                          </p>
                        </div>
                        <Select
                          aria-label={`Status of ${item.paper_title}`}
                          className="h-9 text-sm"
                          value={item.status}
                          onChange={(e) =>
                            move.mutate({ id: item.id, status: e.target.value })
                          }
                        >
                          {Object.entries(STATUS).map(([id, name]) => (
                            <option key={id} value={id}>
                              {name}
                            </option>
                          ))}
                        </Select>
                        <IconButton
                          label={`Remove ${item.paper_title} from the list`}
                          onClick={() => remove.mutate(item.id)}
                        >
                          <Trash2 className="size-4" />
                        </IconButton>
                      </li>
                    ))}
                  </ul>
                </section>
              );
            })}
          </div>
        ) : (
          <EmptyState
            icon={BookOpen}
            title="Nothing to read"
            action={
              <Link to="/library" className={buttonClass()}>
                Go to the library
              </Link>
            }
          >
            Add papers from their menu in the library.
          </EmptyState>
        )
      }
    </Loaded>
  );
}
