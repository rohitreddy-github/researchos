import { History, Pencil, Plus, Trash2 } from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AddToProject } from "@/components/AddToProject";
import { ChatPanel } from "@/components/chat/ChatPanel";
import type { ChatScope } from "@/components/chat/useChat";
import { PaperPicker, type PickedPaper } from "@/components/PaperPicker";
import { Button, IconButton } from "@/components/ui/Button";
import { buttonClass } from "@/components/ui/buttonClass";
import { ConfirmButton, Dialog } from "@/components/ui/Dialog";
import { Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Input, Select } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { plural, timeAgo } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useAction, useApi, useCollections } from "@/lib/queries";
import { libraryQuestions } from "@/lib/questions";
import type { ChatSession, Dashboard } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const CHOSEN = "chosen";

export default function Chat() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [url, setUrl] = useUrlState();
  const [papers, setPapers] = useState<PickedPaper[]>([]);
  const [picking, setPicking] = useState(false);
  const [history, setHistory] = useState(false);
  const collections = useCollections();
  const sessions = useApi<ChatSession[]>(["conversations"], "/chat/history");
  const topics = useApi<Dashboard>(["dashboard"], "/dashboard").data?.topics;
  const current = sessions.data?.find((s) => s.id === id);
  useTitle(current?.title ?? "AI assistant");

  const collection = papers.length ? undefined : url.collection;
  const scope = useMemo<ChatScope>(
    () => ({
      ...(papers.length && { paper_ids: papers.map((p) => p.id) }),
      ...(collection && { collection_id: collection }),
    }),
    [papers, collection],
  );
  const onSession = useCallback(
    (session: string) =>
      void navigate(`/chat/${session}${collection ? `?collection=${collection}` : ""}`),
    [navigate, collection],
  );
  const suggestions = useMemo(
    () => libraryQuestions(topics?.map((t) => t.name) ?? []),
    [topics],
  );

  return (
    <>
      <PageHeader
        title={current?.title ?? "AI assistant"}
        actions={
          <>
            {id && <AddToProject type="chat" id={id} size="md" />}
            <Button onClick={() => setHistory(true)}>
              <History aria-hidden className="size-4" /> Conversations
            </Button>
            {id && (
              <Link to="/chat" className={buttonClass("primary")}>
                <Plus aria-hidden className="size-4" /> New conversation
              </Link>
            )}
          </>
        }
      />
      <ChatPanel
        sessionId={id}
        scope={scope}
        onSession={onSession}
        suggestions={id ? [] : suggestions}
        intro={
          <div className="max-w-xl">
            <h2 className="text-2xl">Ask your papers</h2>
            <p className="mt-2 text-muted">
              Every answer is built from passages in your library. Select a number in the
              text to see the sentence it rests on.
            </p>
          </div>
        }
        toolbar={
          <Select
            aria-label="Papers to use"
            className="h-9 max-w-56 border-0 bg-transparent pl-2 text-sm text-muted"
            value={papers.length ? CHOSEN : (collection ?? "")}
            onChange={(e) => {
              const value = e.target.value;
              if (value === CHOSEN) {
                setPicking(true);
                return;
              }
              setPapers([]);
              setUrl({ collection: value || null });
            }}
          >
            <option value="">Whole library</option>
            {collections.data?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
            <option value={CHOSEN}>
              {papers.length ? plural(papers.length, "chosen paper") : "Chosen papers"}
            </option>
          </Select>
        }
      />
      <Dialog
        open={picking}
        onOpenChange={setPicking}
        title="Choose papers"
        description="Answers will only use these papers."
        className="max-w-xl"
      >
        <PaperPicker selected={papers} onChange={setPapers} max={50} />
        <div className="mt-4 flex justify-end">
          <Button variant="primary" onClick={() => setPicking(false)}>
            Done
          </Button>
        </div>
      </Dialog>
      <Dialog open={history} onOpenChange={setHistory} title="Conversations">
        <Loaded query={sessions} skeleton={<SkeletonList rows={4} className="h-12" />}>
          {(items) =>
            items.length ? (
              <ul className="divide-y">
                {items.map((session) => (
                  <SessionRow
                    key={session.id}
                    session={session}
                    active={session.id === id}
                    onOpen={() => setHistory(false)}
                    onDeleted={() => {
                      if (session.id === id) void navigate("/chat", { replace: true });
                    }}
                  />
                ))}
              </ul>
            ) : (
              <p className="py-4 text-muted">
                Your conversations are kept here once you ask something.
              </p>
            )
          }
        </Loaded>
      </Dialog>
    </>
  );
}

function SessionRow({
  session,
  active,
  onOpen,
  onDeleted,
}: {
  session: ChatSession;
  active: boolean;
  onOpen: () => void;
  onDeleted: () => void;
}) {
  const [title, setTitle] = useState<string | null>(null);
  const touches = ["conversations", "dashboard"];
  const rename = useAction(
    (value: string) => api.patch(`/chat/${session.id}`, { title: value }),
    { touches, onSuccess: () => setTitle(null) },
  );
  const remove = useAction(() => api.delete(`/chat/${session.id}`), {
    touches,
    onSuccess: onDeleted,
  });
  if (title !== null) {
    return (
      <li className="py-2">
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (title.trim()) rename.mutate(title.trim());
          }}
        >
          <Input
            autoFocus
            aria-label="Conversation name"
            maxLength={255}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <Button type="submit" busy={rename.isPending}>
            Save
          </Button>
          <Button variant="ghost" onClick={() => setTitle(null)}>
            Cancel
          </Button>
        </form>
      </li>
    );
  }
  return (
    <li className="flex items-center gap-1 py-2">
      <Link
        to={`/chat/${session.id}`}
        onClick={onOpen}
        aria-current={active ? "page" : undefined}
        className={cn(
          "min-w-0 flex-1 hover:text-primary-text",
          active && "text-primary-text",
        )}
      >
        <span className="block truncate text-sm font-medium">
          {session.title ?? "Untitled conversation"}
        </span>
        <span className="text-[13px] text-muted">
          {timeAgo(session.updated_at ?? session.created_at)}
        </span>
      </Link>
      <IconButton
        label="Rename"
        className="size-8"
        onClick={() => setTitle(session.title ?? "")}
      >
        <Pencil className="size-3.5" />
      </IconButton>
      <ConfirmButton
        title="Delete this conversation?"
        description="Its questions and answers will be deleted. This cannot be undone."
        action="Delete conversation"
        onConfirm={() => remove.mutate()}
        trigger={(open) => (
          <IconButton label="Delete" className="size-8" onClick={open}>
            <Trash2 className="size-3.5" />
          </IconButton>
        )}
      />
    </li>
  );
}
