import { describe, expect, it } from "vitest";
import type { ChatEvent, ChatMessage, Paper } from "@/lib/types";
import { bringUpToDate } from "./index";
import { answerKey, search, type Recording } from "./library";
import { createServer } from "./server";

const paper = (id: string, title: string, year: number, tags: string[] = []) =>
  ({
    id,
    title,
    year,
    tags,
    authors: null,
    keywords: null,
    journal: null,
    conference: null,
    is_favorite: id === "b",
    processing_status: "Ready",
    created_at: `${year}-01-01`,
  }) as unknown as Paper;

const passage = (paper_id: string, text: string) => ({
  chunk_id: `${paper_id}-1`,
  paper_id,
  page: 1,
  section: null,
  text,
});

function library(): Recording {
  const message = {
    id: "m",
    session_id: "s",
    role: "assistant",
    content: "It masks words [1].",
    citations: [{}],
    suggestions: ["What is BERT?", "Never recorded"],
  } as unknown as ChatMessage;
  return {
    recorded_on: "2026-12-14",
    get: {
      "/papers": {
        items: [paper("a", "BERT", 2019, ["encoder"]), paper("b", "SQuAD", 2016)],
        total: 2,
      },
      "/papers/a": { collections: [{ id: "c", name: "Encoders" }] },
      "/papers/b": { collections: [] },
      "/chat/s": { session: { id: "s" }, messages: [message] },
      "/chat/other": { session: { id: "other" }, messages: [] },
      "/knowledge-graph": {
        nodes: [
          { id: "paper:a", type: "paper", label: "BERT", paper_id: "a", degree: 2 },
          { id: "paper:b", type: "paper", label: "SQuAD", paper_id: "b", degree: 1 },
          { id: "topic:qa", type: "topic", label: "qa", degree: 2 },
          { id: "method:masking", type: "method", label: "masking", degree: 1 },
        ],
        edges: [
          { source: "paper:a", target: "topic:qa", relation: "studies" },
          { source: "paper:b", target: "topic:qa", relation: "studies" },
          { source: "paper:a", target: "method:masking", relation: "uses" },
        ],
      },
    },
    searches: {},
    answers: { [answerKey({ question: "What is BERT?" })]: message },
    passages: [
      passage("a", "We mask words at random and predict the masked words."),
      passage("b", "Crowdworkers wrote questions about articles."),
    ],
  };
}

function serve() {
  // A web host may name the file after its address.
  const headers = { "Content-Disposition": 'inline; filename="x-Bxihd0VL.csv"' };
  const file = (name: string) => Promise.resolve(new Response(name, { headers }));
  const data = library();
  const server = createServer(() => Promise.resolve(data), file);
  const send = (method: string, path: string, body?: unknown) =>
    server(
      new Request(`http://demo.test/api/v1${path}`, {
        method,
        body: body === undefined ? undefined : JSON.stringify(body),
      }),
    );
  const read = async <T>(path: string) => (await (await send("GET", path)).json()) as T;
  return { send, read };
}

describe("the demo's server", () => {
  it("filters and sorts the library", async () => {
    const { read } = serve();
    const titles = async (query: string) =>
      (await read<{ items: Paper[] }>(`/papers?${query}`)).items.map((p) => p.title);
    expect(await titles("sort=newest")).toEqual(["BERT", "SQuAD"]);
    expect(await titles("sort=oldest")).toEqual(["SQuAD", "BERT"]);
    expect(await titles("q=bert")).toEqual(["BERT"]);
    expect(await titles("tag=encoder")).toEqual(["BERT"]);
    expect(await titles("collection_id=c")).toEqual(["BERT"]);
    expect(await titles("favorite=true")).toEqual(["SQuAD"]);
    expect(await titles("year_to=2017")).toEqual(["SQuAD"]);
  });

  it("limits the graph to the chosen kinds, papers and number of points", async () => {
    const { read } = serve();
    const points = async (query: string) =>
      (
        await read<{ nodes: { id: string; degree: number }[] }>(`/knowledge-graph?${query}`)
      ).nodes.map((n) => `${n.id} ${n.degree}`);
    expect(await points("types=topic&max_nodes=80")).toEqual([
      "paper:a 1",
      "paper:b 1",
      "topic:qa 2",
    ]);
    expect(await points("types=topic,method&max_nodes=3")).not.toContain(
      "method:masking 1",
    );
    expect(await points("types=topic&max_nodes=80&collection_id=c")).toEqual([
      "paper:a 1",
      "topic:qa 1",
    ]);
  });

  it("hands out the files of a paper or an export", async () => {
    const { send } = serve();
    expect(await (await send("GET", "/papers/a/file")).text()).toBe("a.pdf");
    const exported = await send("GET", "/compare/x/export?format=csv");
    expect(await exported.text()).toBe("x.csv");
    expect(exported.headers.get("Content-Disposition")).toBeNull();
  });

  it("streams a prepared answer and keeps it in the conversation", async () => {
    const { send, read } = serve();
    const response = await send("POST", "/chat", {
      question: "what is bert",
      session_id: "other",
    });
    const events = (await response.text())
      .split("\n\n")
      .filter(Boolean)
      .map((line) => JSON.parse(line.slice(6)) as ChatEvent);
    expect(events[0]).toEqual({ type: "session", session_id: "other" });
    const text = events.map((e) => (e.type === "token" ? e.text : "")).join("");
    expect(text).toBe("It masks words [1].");
    const last = events.at(-1)!;
    expect(last.type === "final" && last.message.suggestions).toEqual(["What is BERT?"]);
    const { messages } = await read<{ messages: ChatMessage[] }>("/chat/other");
    expect(messages.map((m) => m.role)).toEqual(["user", "assistant"]);
  }, 10_000);

  it("says so when it has no answer or cannot save", async () => {
    const { send } = serve();
    const unknown = await send("POST", "/chat", { question: "What is GPT?" });
    expect(unknown.status).toBe(404);
    expect(await unknown.text()).toMatch(/only has answers that were prepared/);
    const change = await send("PATCH", "/papers/a", { is_favorite: true });
    expect(change.status).toBe(403);
    expect(await change.text()).toMatch(/not saved/);
    expect((await send("GET", "/papers/missing")).status).toBe(404);
  });
});

it("finds passages by their words", () => {
  const { results, terms } = search(library(), {
    query: "Which words are masked?",
    filters: {},
    limit: 10,
    offset: 0,
  });
  expect(terms).toEqual(["words", "mask"]);
  expect(results.map((r) => r.title)).toEqual(["BERT"]);
});

it("moves the activity, but not the publications, to the present", () => {
  const recorded =
    '{"recorded_on": "2026-12-14", "created_at": "2026-12-10T08:00:00Z", "date": "2026-12-14", "published": "2019-06-02"}';
  expect(JSON.parse(bringUpToDate(recorded, new Date("2027-01-13T09:00:00Z")))).toEqual({
    recorded_on: "2027-01-13",
    created_at: "2027-01-09T08:00:00Z",
    date: "2027-01-13",
    published: "2019-06-02",
  });
});
