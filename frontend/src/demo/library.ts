import type {
  ChatMessage,
  Filters,
  Knowledge,
  KnowledgeGraph,
  Note,
  Page,
  Paper,
  PaperDetail,
  SearchResponse,
  SearchResult,
} from "@/lib/types";

/** What demo/record.mjs saved from a running ResearchOS. */
export interface Recording {
  recorded_on: string;
  /** Answers to GET requests, by address. */
  get: Record<string, unknown>;
  /** Results of the server's own search, by question. */
  searches: Record<string, SearchResponse>;
  answers: Record<string, ChatMessage>;
  passages: {
    chunk_id: string;
    paper_id: string;
    page: number | null;
    section: string | null;
    text: string;
  }[];
}

/** What is asked, and of which papers. */
export interface Question {
  question: string;
  paper_ids?: string[];
}

interface PaperFilters extends Filters {
  q?: string;
  status?: string;
}

/** The same question in other capitals or punctuation finds the same answer. */
export const normalize = (question: string) =>
  question
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();

export const answerKey = ({ question, paper_ids = [] }: Question) =>
  [normalize(question), ...[...paper_ids].sort()].join("|");

const has = (text: string | null, part: string) =>
  text !== null && text.toLowerCase().includes(part.toLowerCase());

const get = <T>(data: Recording, address: string) => data.get[address] as T;
const allPapers = (data: Recording) => get<Page<Paper>>(data, "/papers").items;

function inCollection(data: Recording, paperId: string, collectionId: string) {
  const { collections } = get<PaperDetail>(data, `/papers/${paperId}`);
  return collections.some((c) => c.id === collectionId);
}

function isAbout(data: Recording, paper: Paper, topic: string) {
  const known = get<Knowledge>(data, `/papers/${paper.id}/knowledge`);
  const found = [...known.entities, ...known.methods, ...known.datasets];
  return [paper.title, paper.keywords, ...found.map((f) => f.name)].some((text) =>
    has(text, topic),
  );
}

function matching(data: Recording, f: PaperFilters): Paper[] {
  return allPapers(data).filter(
    (p) =>
      (!f.q ||
        [p.title, p.authors, p.keywords, p.journal, p.conference, ...p.tags].some((text) =>
          has(text, f.q!),
        )) &&
      (!f.status || p.processing_status === f.status) &&
      (!f.year_from || (p.year ?? 0) >= f.year_from) &&
      (!f.year_to || (p.year ?? Infinity) <= f.year_to) &&
      (!f.author || has(p.authors, f.author)) &&
      (!f.venue || has(p.journal, f.venue) || has(p.conference, f.venue)) &&
      (!f.topic || isAbout(data, p, f.topic)) &&
      (!f.tag || p.tags.includes(f.tag)) &&
      (!f.collection_id || inCollection(data, p.id, f.collection_id)) &&
      (!f.favorite || p.is_favorite),
  );
}

const latest = (a: string | null, b: string | null) => (b ?? "").localeCompare(a ?? "");

const ORDERS: Record<string, (a: Paper, b: Paper) => number> = {
  newest: (a, b) => latest(a.created_at, b.created_at),
  oldest: (a, b) => latest(b.created_at, a.created_at),
  title: (a, b) => a.title.localeCompare(b.title),
  year: (a, b) => (b.year ?? 0) - (a.year ?? 0),
  recently_read: (a, b) => latest(a.last_read_at, b.last_read_at),
};

export function listPapers(data: Recording, params: Record<string, string>): Page<Paper> {
  const found = matching(data, {
    ...params,
    year_from: Number(params.year_from ?? 0),
    year_to: Number(params.year_to ?? 0),
    favorite: params.favorite === "true",
  }).sort(ORDERS[params.sort] ?? ORDERS.newest);
  const skip = Number(params.skip ?? 0);
  return {
    items: found.slice(skip, skip + Number(params.limit ?? 50)),
    total: found.length,
  };
}

export const listNotes = (data: Recording, params: Record<string, string>) =>
  get<Note[]>(data, "/notes").filter(
    (note) =>
      (!params.paper_id || note.paper_id === params.paper_id) &&
      (!params.kind || note.kind === params.kind) &&
      (!params.q || has(note.title, params.q) || has(note.content, params.q)),
  );

const COMMON = new Set(
  "a an and are as at be by can do does for from has have how in is it its of on or that the their this to was were what when which who why with".split(
    " ",
  ),
);

/** The words that matter, without their endings. */
const keywords = (text: string) =>
  normalize(text)
    .split(" ")
    .filter((word) => word.length > 1 && !COMMON.has(word))
    .map((word) => (word.length > 5 ? word.replace(/(ing|ed|es|s)$/, "") : word));

/** For questions that were not recorded: passages that share the most unusual words. */
function searchWords(data: Recording, terms: string[]): SearchResult[] {
  const texts = data.passages.map((p) => ` ${normalize(p.text)}`);
  const scores = texts.map(() => 0);
  for (const term of new Set(terms)) {
    const counts = texts.map((text) => text.split(` ${term}`).length - 1);
    const rarity = Math.log(1 + texts.length / (1 + counts.filter(Boolean).length));
    counts.forEach((n, i) => (scores[i] += (rarity * n) / (n + 1.2)));
  }
  const best = data.passages
    .map((passage, i) => ({ passage, score: scores[i] }))
    .filter(({ score }) => score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, 30);
  return allPapers(data)
    .flatMap((p) => {
      const own = best.filter(({ passage }) => passage.paper_id === p.id).slice(0, 3);
      if (!own.length) return [];
      return {
        paper_id: p.id,
        title: p.title,
        authors: p.authors,
        year: p.year,
        venue: p.journal ?? p.conference,
        tags: p.tags,
        is_favorite: p.is_favorite,
        score: own[0].score,
        matches: own.map(({ passage, score }) => ({
          ...passage,
          semantic: 0,
          keyword: score,
        })),
      };
    })
    .sort((a, b) => b.score - a.score);
}

export function search(
  data: Recording,
  request: { query: string; filters: Filters; limit: number; offset: number },
): SearchResponse {
  const { query, filters, limit, offset } = request;
  const started = performance.now();
  const recorded = data.searches[normalize(query)];
  const terms = recorded?.terms ?? keywords(query);
  const allowed = new Set(matching(data, filters).map((p) => p.id));
  const results = (recorded?.results ?? searchWords(data, terms)).filter((r) =>
    allowed.has(r.paper_id),
  );
  return {
    query,
    terms,
    total: results.length,
    results: results.slice(offset, offset + limit),
    took_ms: recorded?.took_ms ?? performance.now() - started,
  };
}

/** The recorded graph holds everything; this keeps what was asked for. */
export function knowledgeGraph(
  data: Recording,
  params: Record<string, string>,
): KnowledgeGraph {
  const full = get<KnowledgeGraph>(data, "/knowledge-graph");
  const papers = full.nodes.filter(
    ({ paper_id }) =>
      paper_id !== undefined &&
      (!params.paper_id || paper_id === params.paper_id) &&
      (!params.collection_id || inCollection(data, paper_id, params.collection_id)),
  );
  const degrees = (edges: KnowledgeGraph["edges"], end: "source" | "target") => {
    const counts = new Map<string, number>();
    for (const edge of edges) counts.set(edge[end], (counts.get(edge[end]) ?? 0) + 1);
    return (node: KnowledgeGraph["nodes"][number]) => ({
      ...node,
      degree: counts.get(node.id) ?? 0,
    });
  };
  const ids = new Set(papers.map((p) => p.id));
  const types = params.types.split(",");
  const entities = full.nodes
    .filter((node) => types.includes(node.type))
    .map(
      degrees(
        full.edges.filter((e) => ids.has(e.source)),
        "target",
      ),
    )
    .filter((node) => node.degree > 0)
    .sort((a, b) => b.degree - a.degree);
  const shown = entities.slice(0, Math.max(0, Number(params.max_nodes) - papers.length));
  for (const { id } of shown) ids.add(id);
  const edges = full.edges.filter((e) => ids.has(e.source) && ids.has(e.target));
  return {
    nodes: [...papers.map(degrees(edges, "source")), ...shown],
    edges,
    total_entities: entities.length,
    shown_entities: shown.length,
  };
}
