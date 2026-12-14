import { NotebookPen, Plus } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded } from "@/components/ui/Feedback";
import { Input, Select } from "@/components/ui/Form";
import { Badge } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useDebounced } from "@/lib/hooks";
import { NOTE_KINDS } from "@/lib/notes";
import { useAction, useApi } from "@/lib/queries";
import type { Note } from "@/lib/types";

export function NotesTab() {
  const navigate = useNavigate();
  const [text, setText] = useState("");
  const [kind, setKind] = useState("");
  const q = useDebounced(text.trim());
  const notes = useApi<Note[]>(["notes"], "/notes", {
    params: { q: q || undefined, kind: kind || undefined },
    keepPrevious: true,
  });
  const create = useAction(
    async () => (await api.post<Note>("/notes", { title: "Untitled note" })).data,
    {
      touches: ["notes", "dashboard"],
      onSuccess: (note) => void navigate(`/workspace/notes/${note.id}`),
    },
  );
  const add = (
    <Button variant="primary" busy={create.isPending} onClick={() => create.mutate()}>
      <Plus aria-hidden className="size-4" /> New note
    </Button>
  );
  return (
    <>
      <div className="mb-2 flex flex-wrap gap-2">
        <Input
          type="search"
          aria-label="Find notes"
          placeholder="Find notes"
          className="min-w-48 flex-1 sm:max-w-sm"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <Select aria-label="Kind" value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="">Any kind</option>
          {Object.entries(NOTE_KINDS).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </Select>
        <div className="sm:ml-auto">{add}</div>
      </div>
      <Loaded query={notes}>
        {(items) =>
          items.length ? (
            <ul className="divide-y">
              {items.map((note) => (
                <li key={note.id} className="py-4">
                  <span className="flex flex-wrap items-center gap-2">
                    <Link
                      to={`/workspace/notes/${note.id}`}
                      className="font-semibold hover:text-primary-text"
                    >
                      {note.title}
                    </Link>
                    {note.kind !== "note" && <Badge>{NOTE_KINDS[note.kind]}</Badge>}
                  </span>
                  <p className="mt-0.5 line-clamp-2 max-w-3xl text-sm text-muted">
                    {note.content || "No text yet"}
                  </p>
                  <p className="mt-1 text-[13px] text-muted">
                    Edited {timeAgo(note.updated_at ?? note.created_at)}
                  </p>
                </li>
              ))}
            </ul>
          ) : q || kind ? (
            <p className="py-10 text-center text-muted">No notes match.</p>
          ) : (
            <EmptyState icon={NotebookPen} title="No notes yet">
              Notes support formatting, formulas, tables, code and images, and can link to
              papers.
            </EmptyState>
          )
        }
      </Loaded>
    </>
  );
}
