import type { ChatEvent, ChatMessage, ChatSession, User } from "@/lib/types";
import {
  answerKey,
  knowledgeGraph,
  listNotes,
  listPapers,
  search,
  type Question,
  type Recording,
} from "./library";

const READ_ONLY =
  "This is a demo, so changes are not saved. Run ResearchOS on your computer to use it with your own papers.";
const UNKNOWN_QUESTION =
  "The demo only has answers that were prepared. Choose one of the suggested questions, or run ResearchOS on your computer to ask your own.";

const json = (value: unknown, status = 200) => Response.json(value, { status });
const done = () => new Response(null, { status: 204 });
const pause = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

interface Conversation {
  session: ChatSession;
  messages: ChatMessage[];
}

/** Answers the website's requests from recorded data, as the real server would. */
export function createServer(
  load: () => Promise<Recording>,
  file: (name: string) => Promise<Response>,
) {
  // The website names the files. Web hosts such as Vercel send names of their own.
  const unnamed = async (name: string) => {
    const response = await file(name);
    const headers = new Headers(response.headers);
    headers.delete("Content-Disposition");
    return new Response(response.body, { status: response.status, headers });
  };
  return async (request: Request): Promise<Response> => {
    const url = new URL(request.url);
    const path = url.pathname.replace(/^\/api\/v1/, "");
    const params = Object.fromEntries(url.searchParams);
    const data = await load();

    if (request.method === "GET") {
      const [, , id, part] = path.split("/");
      if (part === "file") return unnamed(`${id}.pdf`);
      if (part === "export") return unnamed(`${id}.${params.format}`);
      if (path === "/papers") return json(listPapers(data, params));
      if (path === "/notes") return json(listNotes(data, params));
      if (path === "/knowledge-graph") return json(knowledgeGraph(data, params));
      const recorded = data.get[path + url.search] ?? data.get[path];
      return recorded ? json(recorded) : json({ detail: "Not found" }, 404);
    }

    if (path === "/search") return json(search(data, await request.json()));
    if (path === "/chat") return answer(data, await request.json(), request.signal);
    if (path === "/chat/ask") {
      const message = find(data, await request.json());
      return message ? json(message) : json({ detail: UNKNOWN_QUESTION }, 404);
    }
    if (path.endsWith("/regenerate")) {
      const { messages } = data.get[path.replace("/regenerate", "")] as Conversation;
      return stream(messages.at(-1)!, request.signal);
    }
    if (path === "/users/me/preferences") {
      const { preferences } = data.get["/users/me"] as User;
      return json(Object.assign(preferences, await request.json()));
    }
    if (path.endsWith("/reading")) return done();
    return json({ detail: READ_ONLY }, 403);
  };
}

/** The prepared answer, added to the conversation in which it was asked. */
function find(
  data: Recording,
  asked: Question & { session_id?: string },
): ChatMessage | null {
  const recorded = data.answers[answerKey(asked)];
  if (!recorded) return null;
  const message = {
    ...recorded,
    suggestions: recorded.suggestions?.filter(
      (question) => answerKey({ ...asked, question }) in data.answers,
    ),
  };
  if (!asked.session_id || asked.session_id === recorded.session_id) return message;
  const conversation = data.get[`/chat/${asked.session_id}`] as Conversation;
  const next = {
    ...message,
    id: crypto.randomUUID(),
    session_id: asked.session_id,
  };
  conversation.messages.push(
    {
      ...next,
      id: crypto.randomUUID(),
      role: "user",
      content: asked.question,
      citations: [],
    },
    next,
  );
  return next;
}

function answer(
  data: Recording,
  asked: Question & { session_id?: string },
  signal: AbortSignal,
) {
  const message = find(data, asked);
  return message ? stream(message, signal) : json({ detail: UNKNOWN_QUESTION }, 404);
}

/** Writes an answer word by word, with the same events as the server. */
function stream(message: ChatMessage, signal: AbortSignal): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream({
    async start(controller) {
      const send = async (event: ChatEvent, wait: number) => {
        signal.throwIfAborted();
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));
        await pause(wait);
      };
      try {
        await send({ type: "session", session_id: message.session_id }, 500);
        await send({ type: "sources", count: message.citations.length }, 700);
        for (const text of message.content.match(/\s*\S+/g) ?? []) {
          await send({ type: "token", text }, 18);
        }
        await send({ type: "final", message }, 0);
        controller.close();
      } catch (error) {
        controller.error(error);
      }
    },
  });
  return new Response(body, { headers: { "Content-Type": "text/event-stream" } });
}
