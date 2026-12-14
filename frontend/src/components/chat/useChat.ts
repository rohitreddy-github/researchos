import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorMessage, streamEvents } from "@/lib/api";
import { useApi, useMe } from "@/lib/queries";
import type { ChatEvent, ChatMessage, ChatSession } from "@/lib/types";

export interface ChatScope {
  paper_ids?: string[];
  collection_id?: string;
}

interface Conversation {
  session: ChatSession;
  messages: ChatMessage[];
}

/** The exchange that is being answered. `before` are the messages it follows. */
interface Pending {
  before: ChatMessage[];
  question: string;
  text: string;
  sources: number | null;
  error: string | null;
}

const KEY = "conversation";

export function useChat(
  sessionId: string | undefined,
  scope: ChatScope,
  onSession: (id: string) => void,
) {
  const client = useQueryClient();
  const stream = useMe().data?.preferences.stream_answers ?? true;
  const [pending, setPending] = useState<Pending | null>(null);
  // Not while an answer is written: the saved conversation, which does not have it yet,
  // could arrive after the answer and replace it.
  const conversation = useApi<Conversation>([KEY, sessionId], `/chat/${sessionId}`, {
    enabled: sessionId !== undefined && pending === null,
  });
  const request = useRef<AbortController | null>(null);
  const current = useRef(sessionId);

  // Another conversation was opened: forget the answer that was being written.
  useEffect(() => {
    if (current.current === sessionId) return;
    current.current = sessionId;
    request.current?.abort();
    request.current = null;
    setPending(null);
  }, [sessionId]);

  useEffect(() => () => request.current?.abort(), []);

  const messages = pending?.before ?? conversation.data?.messages ?? [];
  const busy = pending !== null && pending.error === null;

  const run = useCallback(
    async (question: string, before: ChatMessage[], regenerate: boolean) => {
      const controller = new AbortController();
      request.current = controller;
      setPending({ before, question, text: "", sources: null, error: null });
      const update = (change: (p: Pending) => Partial<Pending>) => {
        if (request.current !== controller) return;
        setPending((p) => p && { ...p, ...change(p) });
      };
      let failed = false;

      const handle = (event: ChatEvent) => {
        if (request.current !== controller) return;
        if (event.type === "session") {
          if (current.current !== event.session_id) {
            current.current = event.session_id;
            onSession(event.session_id);
          }
        } else if (event.type === "sources") update(() => ({ sources: event.count }));
        else if (event.type === "token") update((p) => ({ text: p.text + event.text }));
        else if (event.type === "error") {
          failed = true;
          update(() => ({ error: event.message }));
        } else finish(event.message);
      };

      const finish = (answer: ChatMessage) => {
        const asked: ChatMessage = {
          ...answer,
          id: `question-${answer.id}`,
          role: "user",
          content: question,
          citations: [],
        };
        client.setQueryData<Conversation>([KEY, answer.session_id], (old) => ({
          session: old?.session ?? {
            id: answer.session_id,
            title: question,
            created_at: answer.created_at,
            updated_at: null,
          },
          messages: [...before, asked, answer],
        }));
      };

      try {
        const id = current.current;
        if (regenerate) {
          const options = {
            method: "POST",
            body: scope,
            signal: controller.signal,
          } as const;
          await streamEvents(`/chat/${id}/regenerate`, handle, options);
        } else {
          const body = { question, session_id: id, ...scope };
          if (stream) {
            const options = { method: "POST", body, signal: controller.signal } as const;
            await streamEvents("/chat", handle, options);
          } else {
            const { data } = await api.post<ChatMessage>("/chat/ask", body, {
              signal: controller.signal,
            });
            handle({ type: "session", session_id: data.session_id });
            finish(data);
          }
        }
      } catch (error) {
        if (controller.signal.aborted) {
          // Stopped by the user. The server keeps what was written up to now.
          if (request.current === controller) setTimeout(refresh, 600);
        } else {
          failed = true;
          update(() => ({ error: errorMessage(error) }));
        }
      }
      if (request.current === controller) {
        request.current = null;
        if (!failed && !controller.signal.aborted) setPending(null);
      }
      void client.invalidateQueries({ queryKey: ["conversations"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });

      function refresh() {
        void client
          .invalidateQueries({ queryKey: [KEY, current.current] })
          .then(() => setPending((p) => (p?.before === before ? null : p)));
      }
    },
    [client, onSession, scope, stream],
  );

  return {
    conversation,
    messages,
    pending,
    busy,
    ask: (question: string) => {
      if (!busy && question.trim()) void run(question.trim(), messages, false);
    },
    regenerate: () => {
      const last = messages.findLastIndex((m) => m.role === "user");
      if (!busy && last >= 0)
        void run(messages[last].content, messages.slice(0, last), true);
    },
    stop: () => request.current?.abort(),
  };
}
