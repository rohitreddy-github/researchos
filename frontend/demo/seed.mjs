// Fills a new ResearchOS with the demo's sample library. See README.md in this folder.
import fs from "node:fs";
import path from "node:path";
import { byModel, call, finished, psql, signIn } from "./client.mjs";

const [folder] = process.argv.slice(2);
if (!folder) throw new Error("Usage: node demo/seed.mjs <folder with the PDFs>");
await signIn();

for (const name of fs.readdirSync(folder).filter((f) => f.endsWith(".pdf"))) {
  const form = new FormData();
  form.append("file", new Blob([fs.readFileSync(path.join(folder, name))]), name);
  // A paper that is already there is refused.
  await call("POST", "/papers", form).catch((error) => console.log(error.message));
}
const ready = () =>
  finished("/papers?limit=50", ({ items }) =>
    items.every((p) => ["Ready", "Failed"].includes(p.processing_status)) ? items : null,
  );
const papers = await ready();
for (const { id, title } of papers) {
  await byModel(async () => {
    const { profile } = await call("GET", `/papers/${id}/knowledge`);
    if (profile.extraction_mode === "llm") return true;
    console.log(`Reading again: ${title}`);
    await call("POST", "/papers/reprocess", { paper_id: id });
    await ready();
  });
}
// Everything else is made anew, so that this script can be repeated.
for (const address of [
  "/projects",
  "/notes",
  "/collections",
  "/compare",
  "/literature-review",
  "/research-gap",
  "/bookmarks",
  "/reading-list",
  "/search/saved",
]) {
  for (const { id } of await call("GET", address)) await call("DELETE", `${address}/${id}`);
}
const paper = (title) => papers.find((p) => p.title.startsWith(title)).id;
const id = {
  bert: paper("BERT"),
  elmo: paper("Deep contextualized"),
  squad: paper("SQuAD"),
  sbert: paper("Sentence-BERT"),
  dpr: paper("Dense Passage"),
  bart: paper("BART"),
  simcse: paper("SimCSE"),
  prefix: paper("Prefix-Tuning"),
};
console.log("Papers are ready");

const details = {
  bert: { tags: ["encoder", "pretraining"], is_favorite: true },
  elmo: { tags: ["pretraining"] },
  squad: { tags: ["benchmark", "question answering"] },
  sbert: { tags: ["embeddings"] },
  dpr: { tags: ["question answering", "retrieval"], is_favorite: true },
  bart: { tags: ["generation", "pretraining"] },
  simcse: { tags: ["embeddings"], is_favorite: true },
  prefix: { tags: ["fine-tuning", "generation"] },
};
for (const [name, changes] of Object.entries(details)) {
  await call("PATCH", `/papers/${id[name]}`, changes);
}

const collections = [
  ["Sentence embeddings", "One vector per sentence.", ["bert", "sbert", "simcse"]],
  ["Question answering", "Finding and reading answers.", ["squad", "bert", "dpr"]],
  ["Text generation", "Models that write.", ["bart", "prefix"]],
];
for (const [name, description, members] of collections) {
  const { id: collection } = await call("POST", "/collections", { name, description });
  const paper_ids = members.map((m) => id[m]);
  await call("POST", `/collections/${collection}/papers`, { paper_ids });
}

const CONTRASTIVE = String.raw`Pull a sentence towards its positive pair and away from the rest of the batch:

$$
\ell_i = -\log \frac{e^{\mathrm{sim}(h_i, h_i^+)/\tau}}{\sum_{j=1}^{N} e^{\mathrm{sim}(h_i, h_j^+)/\tau}}
$$

- The unsupervised version encodes **the same sentence twice**. Only the dropout mask differs.
- The supervised version uses entailment pairs, with contradictions as hard negatives.

Compare with the in-batch negatives of the retrieval paper: the idea is the same, for questions and passages.`;
const notes = [
  {
    title: "The contrastive loss in one line",
    content: CONTRASTIVE,
    paper_id: id.simcse,
    page: 3,
  },
  {
    title: "Why not BERT for search?",
    content:
      "BERT has to read every pair of sentences together, so comparing a large collection takes hours.\n\nTwo encoders that each give one vector make the comparison a dot product.",
    paper_id: id.sbert,
    page: 1,
  },
  {
    title: "Reading order",
    content:
      "| Step | Paper | Why |\n|---|---|---|\n| 1 | BERT | The encoder everything else builds on |\n| 2 | Sentence-BERT | From pairs to single vectors |\n| 3 | SimCSE | Better vectors without labels |\n| 4 | Dense Passage Retrieval | The same idea, used for search |",
  },
  {
    title: "Can dropout replace hard negatives in retrieval?",
    content:
      "SimCSE gets good sentence vectors from dropout alone. Would the same trick help a passage retriever when there are few labelled questions?",
    kind: "idea",
    paper_id: id.simcse,
  },
  {
    title: "Prefix-tuning works best when data is scarce",
    content:
      "Expect a larger advantage over full fine-tuning below a few hundred examples. Test on one summarisation set.",
    kind: "hypothesis",
    paper_id: id.prefix,
  },
];
const made = [];
for (const note of notes) made.push(await call("POST", "/notes", note));

for (const [name, page, label] of [
  ["bert", 3, "Model sizes"],
  ["dpr", 5, "Retrieval accuracy"],
  ["simcse", 4, "Dropout as noise"],
]) {
  await call("POST", "/bookmarks", { paper_id: id[name], page, label });
}
for (const [name, status] of [
  ["prefix", "to_read"],
  ["elmo", "to_read"],
  ["dpr", "reading"],
  ["bert", "done"],
  ["sbert", "done"],
]) {
  const item = await call("POST", "/reading-list", { paper_id: id[name] });
  await call("PATCH", `/reading-list/${item.id}`, { status });
}
for (const [name, query] of [
  ["Small training sets", "training with few labelled examples"],
  ["Negatives", "choosing negative examples"],
]) {
  await call("POST", "/search/saved", { name, query, filters: {} });
}

/** Waits for the result and starts again when the AI model was not available. */
const write = (start, address, body) =>
  byModel(async () => {
    const { id: started } = await call("POST", start, body);
    const result = await finished(`${address}/${started}`, (r) =>
      ["pending", "running", "generating"].includes(r.status) ? null : r,
    );
    if ((result.mode ?? result.data?.mode) === "llm") return result;
    await call("DELETE", `${address}/${started}`);
  });
const compare = (...members) =>
  write("/compare", "/compare", { paper_ids: members.map((m) => id[m]) });
await compare("elmo", "bert", "bart");
const comparison = await compare("sbert", "simcse");
const review = await write("/literature-review", "/literature-review", {
  topic: "Sentence and passage embeddings from pretrained language models",
  paper_ids: [id.bert, id.sbert, id.dpr, id.simcse],
});
const report = await write("/research-gap/analyze", "/research-gap", {
  title: "All papers",
});

const project = await call("POST", "/projects", {
  title: "Better retrieval with few labels",
  description:
    "Can the training tricks for sentence embeddings improve a passage retriever when labelled questions are scarce?",
});
const address = `/projects/${project.id}`;
for (const [item_type, item_id] of [
  ["paper", id.dpr],
  ["paper", id.simcse],
  ["comparison", comparison.id],
  ["review", review.id],
  ["note", made[3].id],
  ["gap", report.gaps[0].id],
]) {
  await call("POST", `${address}/items`, { item_type, item_id });
}
for (const [title, done] of [
  ["Read the training details of Dense Passage Retrieval", true],
  ["Compare Sentence-BERT with SimCSE", true],
  ["Choose a small question answering set", false],
  ["Write the plan for the first experiment", false],
]) {
  const { id: task } = await call("POST", `${address}/tasks`, { title });
  if (done) await call("PATCH", `${address}/tasks/${task}`, { done });
}
psql("UPDATE users SET role = 'admin'"); // so that the demo can show the admin page
console.log("The sample library is ready. Next: node demo/record.mjs");
