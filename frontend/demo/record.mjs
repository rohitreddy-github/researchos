// Records everything the website needs from a running ResearchOS into library/.
// Run demo/seed.mjs first. See README.md in this folder.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { answerKey, normalize } from "../src/demo/library.ts";
import { libraryQuestions, PAPER_QUESTIONS } from "../src/lib/questions.ts";
import { byModel, call, psql, request, signIn } from "./client.mjs";

const FOLDER = new URL("./library/", import.meta.url);
const FILE = new URL("library.json", FOLDER);
const REDIS = process.env.DEMO_REDIS ?? "resai-demo-redis-1";

// Kept as conversations, next to the questions that the website suggests itself.
const CONVERSATIONS = [
  "When does prefix-tuning beat full fine-tuning?",
  "How does Dense Passage Retrieval choose its negative examples?",
  "How do Sentence-BERT and SimCSE turn a sentence into a vector?",
];
const SEARCHES = [
  "why comparing pairs of sentences is slow",
  "freezing the weights of the language model",
  "how well do people answer these questions",
  "masking words during pretraining",
  "choosing negative examples",
  "training with few labelled examples",
];

fs.mkdirSync(FOLDER, { recursive: true });
// A run that was interrupted, for example by a limit of the AI model, can be continued.
const started = fs.existsSync(FILE);
const { answers, get } = started
  ? JSON.parse(fs.readFileSync(FILE, "utf8"))
  : { answers: {}, get: {} };
const data = { recorded_on: "", get, searches: {}, answers, passages: [] };
const save = () => fs.writeFileSync(FILE, `${JSON.stringify(data, null, 1)}\n`);

await signIn();
if (!started) {
  for (const { id } of await call("GET", "/chat/history"))
    await call("DELETE", `/chat/${id}`);
}
const { items: papers } = await call("GET", "/papers?limit=50");
const { topics } = await call("GET", "/dashboard");

async function ask(question, { paper_ids, keep = false } = {}) {
  const key = answerKey({ question, paper_ids });
  if (!answers[key]) {
    let tries = 0;
    const answer = await byModel(async () => {
      for (;;) {
        const reply = await call("POST", "/chat/ask", { question, paper_ids });
        // Small models sometimes refuse or forget the sources. The third reply counts.
        tries += 1;
        if (reply.citations.length && reply.mode === "llm") return reply;
        if (reply.mode === "insufficient" && tries >= 3) return reply;
        await call("DELETE", `/chat/${reply.session_id}`);
        if (reply.mode === "evidence") return null;
      }
    });
    const address = `/chat/${answer.session_id}`;
    answers[key] = answer;
    get[address] = await call("GET", address);
    if (!keep) await call("DELETE", address);
    save();
    console.log(`${answer.mode}, ${answer.citations.length} sources: ${question}`);
    await new Promise((resolve) => setTimeout(resolve, 4000)); // free models are limited
  }
  return answers[key];
}

const first = [];
for (const question of [...CONVERSATIONS, ...libraryQuestions(topics.map((t) => t.name))]) {
  first.push(await ask(question, { keep: true }));
}
for (const { suggestions = [] } of first) {
  for (const next of suggestions) await ask(next);
}
for (const paper of papers) {
  for (const question of PAPER_QUESTIONS) await ask(question, { paper_ids: [paper.id] });
}

if (!(await call("GET", "/search/history")).length) {
  for (const query of SEARCHES) await call("POST", "/search", { query, limit: 10 });
}
for (const query of SEARCHES) {
  data.searches[normalize(query)] = await call("POST", "/search", { query, limit: 50 });
}
psql(fs.readFileSync(new URL("activity.sql", import.meta.url), "utf8"));
execFileSync("docker", ["exec", REDIS, "redis-cli", "FLUSHALL"]); // cached numbers
data.recorded_on = new Date().toISOString().slice(0, 10);

const record = async (address, as = address) => (get[as] = await call("GET", address));
const ids = (list) => list.map((item) => item.id);

for (const address of [
  "/users/me",
  "/users/me/ai-status",
  "/papers/status",
  "/papers/tags",
  "/dashboard",
  "/reading-list",
  "/search/saved",
  "/search/history",
  "/admin/metrics",
  "/admin/users",
  ...[7, 30, 90, 365].map((days) => `/analytics?days=${days}`),
  ...[1, 2, 3, 5].map((n) => `/citations/graph?min_citations=${n}`),
]) {
  await record(address);
}
get["/auth/providers"] = { google_client_id: null };
await record("/papers?limit=50", "/papers");
await record(
  "/knowledge-graph?types=topic,method,dataset,author,organization,venue&max_nodes=500",
  "/knowledge-graph",
);
for (const id of ids(papers)) {
  await record(`/papers/${id}`);
  for (const part of ["knowledge", "related", "citations"]) {
    await record(`/papers/${id}/${part}`);
  }
  await record(`/bookmarks?paper_id=${id}`);
}
for (const address of [
  "/collections",
  "/projects",
  "/notes",
  "/compare",
  "/literature-review",
  "/research-gap",
]) {
  for (const id of ids(await record(address))) await record(`${address}/${id}`);
}
await record("/bookmarks");
for (const id of ids(await record("/chat/history"))) await record(`/chat/${id}`);
for (const { id } of get["/research-gap"]) {
  for (const gap of ids(get[`/research-gap/${id}`].gaps)) {
    await record(`/research-gap/gaps/${gap}`);
  }
}
data.passages = JSON.parse(
  psql(`SELECT json_agg(json_build_object(
    'chunk_id', id, 'paper_id', paper_id, 'page', page, 'section', section, 'text', chunk_text
  ) ORDER BY paper_id, chunk_index) FROM document_chunks`),
);
save();

const download = async (address, name) =>
  fs.writeFileSync(
    new URL(name, FOLDER),
    Buffer.from(await (await request("GET", address)).arrayBuffer()),
  );
for (const id of ids(papers)) await download(`/papers/${id}/file`, `${id}.pdf`);
for (const [address, formats] of [
  ["/compare", ["pdf", "md", "csv"]],
  ["/literature-review", ["pdf", "md"]],
]) {
  for (const id of ids(get[address])) {
    for (const format of formats) {
      await download(`${address}/${id}/export?format=${format}`, `${id}.${format}`);
    }
  }
}
console.log(`Recorded ${Object.keys(get).length} pages of data`);
