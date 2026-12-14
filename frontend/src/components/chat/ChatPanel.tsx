import { ArrowUp, RotateCcw, Square } from "lucide-react";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import type { ChatMessage } from "@/lib/types";
import { CopyButton } from "../CopyButton";
import { EvidenceMargin, type Source } from "../Evidence";
import { Markdown, type CiteSelection } from "../Markdown";
import { IconButton } from "../ui/Button";
import { ErrorState, SkeletonList, Spinner } from "../ui/Feedback";
import { Badge } from "../ui/Layout";
import { useChat, type ChatScope } from "./useChat";

export function ChatPanel({
  sessionId,
  scope,
  onSession,
  suggestions,
  intro,
  toolbar,
}: {
  sessionId?: string;
  scope: ChatScope;
  onSession: (id: string) => void;
  suggestions: string[];
  intro: ReactNode;
  toolbar?: ReactNode;
}) {
  const chat = useChat(sessionId, scope, onSession);
  const { messages, pending, busy } = chat;
  const end = useRef<HTMLDivElement>(null);
  const answers = messages.length + (pending ? 1 : 0);

  useEffect(() => {
    // Show the new question at the top of the view, then let the reader scroll.
    if (answers) end.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [answers, sessionId]);

  const asked = new Set(messages.map((m) => m.content));
  const followUps = messages.at(-1)?.suggestions ?? [];
  const open = [...new Set([...followUps, ...suggestions])]
    .filter((s) => !asked.has(s))
    .slice(0, 4);
  const empty = !messages.length && !pending;
  const loading = sessionId !== undefined && !pending && chat.conversation.isPending;

  if (chat.conversation.error && !pending) {
    return <ErrorState error={chat.conversation.error} />;
  }
  return (
    <div className="flex min-h-[calc(100vh-12rem)] flex-col">
      <div className="flex-1">
        {loading ? (
          <SkeletonList rows={3} className="h-28" />
        ) : empty ? (
          <div className="py-6 sm:py-12">{intro}</div>
        ) : (
          <div className="space-y-9 pb-8" aria-live="polite" aria-busy={busy}>
            {messages.map((message, i) =>
              message.role === "user" ? (
                <Question key={message.id} text={message.content} />
              ) : (
                <Answer
                  key={message.id}
                  message={message}
                  onRegenerate={
                    i === messages.length - 1 && !pending ? chat.regenerate : undefined
                  }
                />
              ),
            )}
            {pending && (
              <>
                <Question text={pending.question} />
                {pending.text && <Markdown>{pending.text}</Markdown>}
                {pending.error ? (
                  <div role="alert" className="flex flex-wrap items-center gap-3 text-sm">
                    <span className="text-danger-text">{pending.error}</span>
                    <button
                      type="button"
                      className="font-medium text-primary-text hover:underline"
                      onClick={() => chat.ask(pending.question)}
                    >
                      Ask again
                    </button>
                  </div>
                ) : (
                  !pending.text && (
                    <p className="flex items-center gap-2.5 text-sm text-muted">
                      <Spinner className="size-4" />
                      {pending.sources === null
                        ? "Looking for relevant passages"
                        : `Reading ${pending.sources} passages`}
                    </p>
                  )
                )}
              </>
            )}
          </div>
        )}
        {!busy && !loading && open.length > 0 && (
          <ul aria-label="Suggested questions" className="mb-6 flex flex-wrap gap-2">
            {open.map((suggestion) => (
              <li key={suggestion}>
                <button
                  type="button"
                  onClick={() => chat.ask(suggestion)}
                  className="rounded-lg border px-3 py-1.5 text-left text-sm hover:bg-card"
                >
                  {suggestion}
                </button>
              </li>
            ))}
          </ul>
        )}
        <div ref={end} className="scroll-mb-40" />
      </div>
      <Composer busy={busy} onAsk={chat.ask} onStop={chat.stop} toolbar={toolbar} />
    </div>
  );
}

const Question = ({ text }: { text: string }) => (
  <h2 className="max-w-3xl whitespace-pre-wrap text-xl leading-snug [overflow-wrap:anywhere]">
    {text}
  </h2>
);

function Answer({
  message,
  onRegenerate,
}: {
  message: ChatMessage;
  onRegenerate?: () => void;
}) {
  const [selection, setSelection] = useState<CiteSelection | null>(null);
  const numbers = useMemo(() => message.citations.map((c) => c.number), [message]);
  const sources = useMemo<Source[]>(
    () =>
      message.citations.map((c) => ({
        ...c,
        passages: [{ page: c.page, section: c.section, text: c.text }],
      })),
    [message],
  );

  return (
    <article className="grid gap-x-10 gap-y-4 lg:grid-cols-[minmax(0,1fr)_19rem]">
      <div className="min-w-0">
        <Markdown citations={numbers} active={selection?.number} onCite={setSelection}>
          {message.content}
        </Markdown>
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <CopyButton
            label="Copy answer"
            text={() => message.content}
            className="-ml-2 size-8"
          />
          {onRegenerate && (
            <IconButton label="Answer again" className="size-8" onClick={onRegenerate}>
              <RotateCcw className="size-4" />
            </IconButton>
          )}
          <AnswerBadges message={message} />
        </div>
      </div>
      <div className="lg:sticky lg:top-20 lg:self-start">
        <EvidenceMargin sources={sources} selection={selection} onSelect={setSelection} />
      </div>
    </article>
  );
}

function AnswerBadges({ message }: { message: ChatMessage }) {
  const { mode, confidence } = message;
  if (mode === "insufficient") return <Badge tone="warning">Not enough evidence</Badge>;
  return (
    <>
      {mode === "evidence" && <Badge>Quoted from your papers, no AI model used</Badge>}
      {confidence !== null && confidence > 0 && (
        <Badge tone={confidence >= 0.6 ? "success" : "warning"}>
          {confidence >= 0.6 ? "Well supported" : "Weakly supported"}
        </Badge>
      )}
    </>
  );
}

function Composer({
  busy,
  onAsk,
  onStop,
  toolbar,
}: {
  busy: boolean;
  onAsk: (question: string) => void;
  onStop: () => void;
  toolbar?: ReactNode;
}) {
  const [text, setText] = useState("");
  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    if (busy || !text.trim()) return;
    onAsk(text);
    setText("");
  };
  return (
    <div className="sticky bottom-0 -mx-1 bg-canvas px-1 pb-4 pt-2">
      <form
        onSubmit={submit}
        className="rounded-xl border bg-raised p-2 focus-within:border-primary"
      >
        <textarea
          aria-label="Your question"
          placeholder="Ask a question about your papers"
          rows={Math.min(6, Math.max(1, text.split("\n").length))}
          maxLength={4000}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              submit();
            }
          }}
          className="block w-full resize-none bg-transparent px-2 py-1.5 outline-none placeholder:text-muted/80"
        />
        <div className="flex items-center justify-between gap-2">
          <div className="min-w-0">{toolbar}</div>
          {busy ? (
            <IconButton label="Stop" variant="secondary" onClick={onStop}>
              <Square className="size-3.5 fill-current" />
            </IconButton>
          ) : (
            <IconButton label="Ask" type="submit" variant="primary" disabled={!text.trim()}>
              <ArrowUp className="size-4" />
            </IconButton>
          )}
        </div>
      </form>
    </div>
  );
}
