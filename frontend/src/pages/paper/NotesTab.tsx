import { BookmarkPlus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PageLink } from "@/components/Evidence";
import { Button, IconButton } from "@/components/ui/Button";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Input, Textarea } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/queries";
import type { Bookmark, Note, PaperDetail } from "@/lib/types";

export function NotesTab({ paper }: { paper: PaperDetail }) {
  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_16rem]">
      <Notes paper={paper} />
      <Bookmarks paper={paper} />
    </div>
  );
}

function Notes({ paper }: { paper: PaperDetail }) {
  const navigate = useNavigate();
  const notes = useApi<Note[]>(["notes", "paper", paper.id], "/notes", {
    params: { paper_id: paper.id },
  });
  const [text, setText] = useState("");
  const create = useAction(
    async () => {
      // The first line is the title, as in most note apps.
      const [first, ...rest] = text.trim().split("\n");
      const title = first.replace(/^#+\s*/, "").slice(0, 120);
      const content = first.length > 120 ? text.trim() : rest.join("\n").trim();
      const body = { title, content, paper_id: paper.id };
      return (await api.post<Note>("/notes", body)).data;
    },
    {
      touches: ["notes", "dashboard"],
      success: "Note saved",
      onSuccess: () => setText(""),
    },
  );

  return (
    <section>
      <h2 className="mb-3 text-lg">Notes</h2>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          if (text.trim()) create.mutate();
        }}
      >
        <Textarea
          aria-label="New note"
          placeholder="Write a note. The first line becomes its title."
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="mt-2 flex justify-end">
          <Button
            type="submit"
            variant="primary"
            size="sm"
            busy={create.isPending}
            disabled={!text.trim()}
          >
            Save note
          </Button>
        </div>
      </form>
      <Loaded query={notes} skeleton={<SkeletonList rows={2} />}>
        {(items) => (
          <ul className="mt-4 divide-y">
            {items.map((note) => (
              <li key={note.id}>
                <button
                  type="button"
                  onClick={() => void navigate(`/workspace/notes/${note.id}`)}
                  className="block w-full py-3 text-left hover:text-primary-text"
                >
                  <span className="font-medium">{note.title}</span>
                  <span className="mt-0.5 line-clamp-2 text-sm text-muted">
                    {note.content || "No text yet"}
                  </span>
                  <span className="text-[13px] text-muted">
                    {timeAgo(note.updated_at ?? note.created_at)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Loaded>
    </section>
  );
}

function Bookmarks({ paper }: { paper: PaperDetail }) {
  const bookmarks = useApi<Bookmark[]>(["bookmarks", "paper", paper.id], "/bookmarks", {
    params: { paper_id: paper.id },
  });
  const [page, setPage] = useState("");
  const [label, setLabel] = useState("");
  const add = useAction(
    () =>
      api.post("/bookmarks", {
        paper_id: paper.id,
        page: page ? Number(page) : null,
        label: label.trim() || null,
      }),
    {
      touches: ["bookmarks"],
      onSuccess: () => {
        setPage("");
        setLabel("");
      },
    },
  );
  const remove = useAction((id: string) => api.delete(`/bookmarks/${id}`), {
    touches: ["bookmarks"],
  });

  return (
    <section>
      <h2 className="mb-3 text-lg">Bookmarks</h2>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          add.mutate();
        }}
        className="flex gap-2"
      >
        <Input
          type="number"
          min={1}
          max={paper.page_count ?? undefined}
          aria-label="Page"
          placeholder="Page"
          className="w-20 shrink-0"
          value={page}
          onChange={(e) => setPage(e.target.value)}
        />
        <Input
          aria-label="What is on this page"
          placeholder="What is there"
          maxLength={255}
          value={label}
          onChange={(e) => setLabel(e.target.value)}
        />
        <IconButton label="Add bookmark" type="submit" disabled={!page && !label.trim()}>
          <BookmarkPlus className="size-4" />
        </IconButton>
      </form>
      <ul className="mt-3 divide-y text-sm">
        {bookmarks.data?.map((bookmark) => (
          <li key={bookmark.id} className="flex items-center gap-2 py-2">
            <PageLink paper={paper} page={bookmark.page} />
            <span className="min-w-0 flex-1 truncate">{bookmark.label}</span>
            <IconButton
              label="Delete bookmark"
              className="size-7"
              onClick={() => remove.mutate(bookmark.id)}
            >
              <Trash2 className="size-3.5" />
            </IconButton>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-[13px] text-muted">
        All bookmarks are in your{" "}
        <Link to="/workspace?tab=bookmarks" className="text-primary-text hover:underline">
          workspace
        </Link>
        .
      </p>
    </section>
  );
}
