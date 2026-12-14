import {
  Bold,
  Code,
  Image,
  Italic,
  Link2,
  List,
  Sigma,
  Table,
  Trash2,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { Markdown } from "@/components/Markdown";
import { PaperPicker } from "@/components/PaperPicker";
import { Button, IconButton } from "@/components/ui/Button";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { useDebounced, useTitle } from "@/lib/hooks";
import { NOTE_KINDS } from "@/lib/notes";
import { useAction, useApi } from "@/lib/queries";
import type { Note, NoteKind } from "@/lib/types";

export default function NoteEditor() {
  const { id = "" } = useParams();
  const note = useApi<Note>(["notes", "one", id], `/notes/${id}`, { fresh: true });
  useTitle(note.data?.title ?? "Note");
  return (
    <Loaded query={note} skeleton={<SkeletonList rows={2} className="h-40" />}>
      {(data) => <Editor key={id} note={data} />}
    </Loaded>
  );
}

/** Text to put around the selection, and what to write when nothing is selected. */
const FORMATS: [
  label: string,
  icon: LucideIcon,
  before: string,
  after: string,
  sample: string,
][] = [
  ["Bold", Bold, "**", "**", "bold text"],
  ["Italic", Italic, "_", "_", "italic text"],
  ["List", List, "\n- ", "\n", "item"],
  ["Link", Link2, "[", "](https://)", "link text"],
  ["Image", Image, "![", "](https://)", "description"],
  ["Code", Code, "\n```\n", "\n```\n", "code"],
  ["Formula", Sigma, "\n$$\n", "\n$$\n", "E = mc^2"],
  ["Table", Table, "\n| ", " | Column |\n| --- | --- |\n|  |  |\n", "Column"],
];

type Draft = Pick<Note, "title" | "content" | "kind" | "links">;

function Editor({ note }: { note: Note }) {
  const navigate = useNavigate();
  const [draft, setDraft] = useState<Draft>({
    title: note.title,
    content: note.content,
    kind: note.kind,
    links: note.links,
  });
  const [tab, setTab] = useState<"write" | "preview">("write");
  const [linking, setLinking] = useState(false);
  const area = useRef<HTMLTextAreaElement>(null);
  const state = useAutosave(note.id, draft);
  const remove = useAction(() => api.delete(`/notes/${note.id}`), {
    touches: ["notes", "dashboard", "projects"],
    success: "Note deleted",
    onSuccess: () => void navigate("/workspace?tab=notes", { replace: true }),
  });
  const change = (changes: Partial<Draft>) => setDraft((old) => ({ ...old, ...changes }));

  const insert = (before: string, after: string, sample: string) => {
    const el = area.current;
    if (!el) return;
    const { selectionStart: start, selectionEnd: end, value } = el;
    const middle = value.slice(start, end) || sample;
    change({ content: value.slice(0, start) + before + middle + after + value.slice(end) });
    requestAnimationFrame(() => {
      el.focus();
      el.setSelectionRange(start + before.length, start + before.length + middle.length);
    });
  };
  const papers = draft.links.filter((l) => l.type === "paper");

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-2 text-sm text-muted">
        <Link to="/workspace?tab=notes" className="hover:text-ink">
          Notes
        </Link>
        <span
          role="status"
          className={cn("mr-auto", state === "failed" && "text-danger-text")}
        >
          {{ saved: "Saved", saving: "Saving", failed: "Not saved. Trying again." }[state]}
        </span>
        <Select
          aria-label="Kind of note"
          className="h-8 text-[13px]"
          value={draft.kind}
          onChange={(e) => change({ kind: e.target.value as NoteKind })}
        >
          {Object.entries(NOTE_KINDS).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </Select>
        <AddToProject type="note" id={note.id} />
        <ConfirmButton
          title="Delete this note?"
          description="This cannot be undone."
          action="Delete note"
          onConfirm={() => remove.mutate()}
          trigger={(confirm) => (
            <IconButton label="Delete note" className="size-8" onClick={confirm}>
              <Trash2 className="size-4" />
            </IconButton>
          )}
        />
      </div>
      <h1 className="sr-only">{draft.title || "Untitled note"}</h1>
      <input
        aria-label="Title"
        maxLength={255}
        value={draft.title}
        onChange={(e) => change({ title: e.target.value })}
        className="w-full bg-transparent text-[26px] font-semibold tracking-tight outline-none placeholder:text-muted"
        placeholder="Title"
      />
      <div className="my-3 flex flex-wrap items-center gap-2 text-sm">
        <span className="text-muted">Papers:</span>
        {note.paper_id && !papers.some((l) => l.id === note.paper_id) && (
          <Link
            to={`/papers/${note.paper_id}`}
            className="text-primary-text hover:underline"
          >
            {note.page ? `The paper, page ${note.page}` : "The paper this is about"}
          </Link>
        )}
        {papers.map((link) => (
          <Link
            key={link.id}
            to={`/papers/${link.id}`}
            className="max-w-xs truncate text-primary-text hover:underline"
          >
            {link.label}
          </Link>
        ))}
        <Button size="sm" variant="ghost" onClick={() => setLinking(true)}>
          Link papers
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-0.5 border-y py-1">
        {FORMATS.map(([label, Icon, before, after, sample]) => (
          <IconButton
            key={label}
            label={label}
            className="size-8"
            disabled={tab === "preview"}
            onClick={() => insert(before, after, sample)}
          >
            <Icon className="size-4" />
          </IconButton>
        ))}
        {/* Side by side on wide screens, one at a time on small ones. */}
        <div className="ml-auto flex gap-1 lg:hidden">
          {(["write", "preview"] as const).map((name) => (
            <Button
              key={name}
              size="sm"
              variant={tab === name ? "secondary" : "ghost"}
              aria-pressed={tab === name}
              onClick={() => setTab(name)}
            >
              {name === "write" ? "Write" : "Preview"}
            </Button>
          ))}
        </div>
      </div>
      <div className="grid lg:grid-cols-2 lg:divide-x">
        <textarea
          ref={area}
          aria-label="Note, in Markdown"
          placeholder="Write in Markdown. Use $x$ for formulas."
          maxLength={200_000}
          value={draft.content}
          onChange={(e) => change({ content: e.target.value })}
          className={cn(
            "min-h-[60vh] w-full resize-y bg-transparent py-4 font-mono text-[13.5px] leading-relaxed outline-none placeholder:text-muted lg:block lg:pr-6",
            tab === "preview" && "hidden",
          )}
        />
        <div className={cn("min-w-0 py-4 lg:block lg:pl-6", tab === "write" && "hidden")}>
          {draft.content ? (
            <Markdown>{draft.content}</Markdown>
          ) : (
            <p className="text-muted">The formatted note appears here.</p>
          )}
        </div>
      </div>

      <Dialog
        open={linking}
        onOpenChange={setLinking}
        title="Link papers to this note"
        className="max-w-xl"
      >
        <PaperPicker
          max={20}
          selected={papers.map((l) => ({ id: l.id, title: l.label }))}
          onChange={(chosen) =>
            change({
              links: [
                ...draft.links.filter((l) => l.type !== "paper"),
                ...chosen.map((p) => ({ type: "paper", id: p.id, label: p.title })),
              ],
            })
          }
        />
        <div className="mt-4 flex justify-end">
          <Button variant="primary" onClick={() => setLinking(false)}>
            Done
          </Button>
        </div>
      </Dialog>
    </>
  );
}

/** Saves a moment after the last change, again when it failed, and when leaving the page. */
function useAutosave(id: string, draft: Draft): "saved" | "saving" | "failed" {
  const settled = useDebounced(draft, 800);
  const [saved, setSaved] = useState(draft);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const { mutate } = useAction(
    (value: Draft) =>
      api.patch(`/notes/${id}`, { ...value, title: value.title || "Untitled" }),
    { touches: ["notes"] },
  );

  useEffect(() => {
    if (settled === saved) return;
    mutate(settled, {
      onSuccess: () => {
        setSaved(settled);
        setFailed(false);
      },
      onError: () => {
        setFailed(true);
        setTimeout(() => setAttempt((n) => n + 1), 5000);
      },
    });
    // `saved` is the outcome of this effect, not a reason to run it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settled, attempt, mutate]);

  const latest = useRef({ draft, saved });
  useEffect(() => {
    latest.current = { draft, saved };
  });
  useEffect(
    () => () => {
      if (latest.current.draft !== latest.current.saved) mutate(latest.current.draft);
    },
    [mutate],
  );
  return draft === saved ? "saved" : failed ? "failed" : "saving";
}
