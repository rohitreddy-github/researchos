// Shapes returned by the API. See backend/app/schemas and the OpenAPI page at /docs.

export interface Preferences {
  theme: "light" | "dark" | "system";
  default_year_from: number | null;
  stream_answers: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  avatar: string | null;
  role: "user" | "admin";
  is_active: boolean;
  has_password: boolean;
  google_connected: boolean;
  preferences: Preferences;
  created_at: string;
}

export interface AiStatus {
  available: boolean;
  provider: string | null;
  model: string | null;
  embedding_model: string;
  reranker: string | null;
}

export interface Page<T> {
  items: T[];
  total: number;
}

export type PaperStatus =
  | "Uploaded"
  | "Queued"
  | "Processing"
  | "Embedding"
  | "Extracting Knowledge"
  | "Ready"
  | "Failed";

export interface Paper {
  id: string;
  title: string;
  abstract: string | null;
  authors: string | null;
  journal: string | null;
  conference: string | null;
  doi: string | null;
  year: number | null;
  keywords: string | null;
  tags: string[];
  is_favorite: boolean;
  processing_status: PaperStatus;
  processing_error: string | null;
  file_size: number | null;
  page_count: number | null;
  used_ocr: boolean;
  last_read_at: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface PaperDetail extends Paper {
  collections: { id: string; name: string }[];
}

export interface Job {
  paper_id: string;
  title: string;
  status: PaperStatus;
  error: string | null;
  job_id: string;
  stage: string | null;
  progress: number;
  attempts: number;
  chunk_count: number | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface Evidenced {
  id: string;
  page: number | null;
  evidence: string | null;
}

export interface Knowledge {
  profile: {
    summary: string | null;
    problem: string | null;
    objective: string | null;
    methodology: string | null;
    architecture: string | null;
    results: string | null;
    extraction_mode: "evidence" | "llm";
  } | null;
  entities: (Evidenced & { name: string; label: string })[];
  methods: (Evidenced & { name: string; description: string | null })[];
  datasets: (Evidenced & { name: string; description: string | null })[];
  metrics: (Evidenced & { name: string; value: string | null })[];
  contributions: (Evidenced & { description: string })[];
  limitations: (Evidenced & { description: string })[];
  future_work: (Evidenced & { description: string })[];
  claims: (Evidenced & { winner: string; loser: string })[];
}

export interface PaperCitations {
  references: {
    index: number;
    raw_text: string;
    title: string | null;
    authors: string | null;
    year: number | null;
    doi: string | null;
    paper_id: string | null;
  }[];
  cited_by: {
    paper_id: string;
    title: string;
    authors: string | null;
    year: number | null;
  }[];
}

export interface RelatedPaper {
  paper_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  similarity: number;
  score: number;
  shared: Record<string, string[]>;
}

export interface Collection {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  paper_count: number;
}

export interface Filters {
  year_from?: number;
  year_to?: number;
  author?: string;
  venue?: string;
  topic?: string;
  tag?: string;
  collection_id?: string;
  favorite?: boolean;
}

export interface SearchResult {
  paper_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  venue: string | null;
  tags: string[];
  is_favorite: boolean;
  score: number;
  matches: {
    chunk_id: string;
    page: number | null;
    section: string | null;
    text: string;
    semantic: number;
    keyword: number;
  }[];
}

export interface SearchResponse {
  query: string;
  total: number;
  terms: string[];
  took_ms: number;
  results: SearchResult[];
}

export interface SearchHistoryItem {
  id: string;
  query: string;
  result_count: number | null;
  created_at: string;
}

export interface SavedSearch {
  id: string;
  name: string;
  query: string;
  filters: Filters | null;
  created_at: string;
}

export interface Citation {
  number: number;
  chunk_id: string;
  paper_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  page: number | null;
  section: string | null;
  text: string;
  score: number;
}

export interface ChatSession {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  confidence: number | null;
  mode: "llm" | "evidence" | "insufficient" | null;
  created_at: string;
  /** Follow-up questions. Only sent with a new answer. */
  suggestions?: string[];
}

export type ChatEvent =
  | { type: "session"; session_id: string }
  | { type: "sources"; count: number }
  | { type: "token"; text: string }
  | { type: "final"; message: ChatMessage }
  | { type: "error"; message: string };

export interface ComparisonSummary {
  id: string;
  name: string | null;
  summary: string | null;
  created_at: string;
}

export interface Comparison extends ComparisonSummary {
  data: {
    mode: "llm" | "evidence";
    papers: {
      id: string;
      title: string;
      authors: string | null;
      year: number | null;
      venue: string | null;
    }[];
    categories: {
      category: string;
      details: Record<string, string>;
      sources: Record<string, { page: number | null; text: string }[]>;
    }[];
    key_differences: string[];
    recommendation: string;
  };
}

export type RunStatus = "pending" | "running" | "generating" | "completed" | "failed";

export interface ReviewSummary {
  id: string;
  topic: string | null;
  title: string | null;
  status: RunStatus;
  error: string | null;
  mode: "llm" | "evidence" | null;
  created_at: string;
  updated_at: string;
}

interface ReviewCitation {
  number: number;
  paper_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  label: string;
  evidence: { page: number | null; text: string }[];
}

export interface ReviewSection {
  id: string;
  title: string;
  content: string | null;
  order_index: number;
}

export interface Review extends ReviewSummary {
  paper_ids: string[] | null;
  citations: ReviewCitation[] | null;
  sections: ReviewSection[];
}

export interface GapEvidence {
  paper_id: string;
  title: string;
  page: number | null;
  text: string;
}

export type Level = "High" | "Medium" | "Low";

export interface Gap {
  id: string;
  report_id: string;
  gap_type: string;
  title: string;
  description: string;
  reasoning: string;
  confidence: number;
  novelty: Level;
  novelty_score: number;
  paper_ids: string[];
  evidence: GapEvidence[];
  questions: {
    id: string;
    question: string;
    motivation: string;
    novelty: Level;
    feasibility: string;
    expected_impact: string;
  }[];
}

export interface GapReportSummary {
  id: string;
  title: string;
  status: RunStatus;
  stage: string | null;
  error: string | null;
  mode: "llm" | "evidence" | null;
  created_at: string;
  completed_at: string | null;
}

interface CoverageRow {
  name: string;
  count: number;
  share: number;
}

export interface Theme {
  name: string;
  paper_count: number;
  evidence: GapEvidence[];
}

export interface GapAnalysis {
  paper_count: number;
  clusters: { label: string; keywords: string[]; paper_ids: string[] }[];
  coverage: Record<"methods" | "datasets" | "metrics", CoverageRow[]>;
  missing_pairs: { left: string; right: string; kind: string; expected: number }[];
  trends: {
    name: string;
    kind: string;
    direction: "emerging" | "growing" | "declining";
    by_year: Record<string, number>;
  }[];
  limitation_themes: Theme[];
  future_themes: Theme[];
  contradictions: {
    first: string;
    second: string;
    first_better: GapEvidence[];
    second_better: GapEvidence[];
  }[];
}

export interface GapReport extends GapReportSummary {
  paper_ids: string[];
  analysis: GapAnalysis | null;
  gaps: Gap[];
}

export interface KnowledgeGraph {
  nodes: {
    id: string;
    type: string;
    label: string;
    degree: number;
    paper_id?: string;
    year?: number | null;
  }[];
  edges: { source: string; target: string; relation: string }[];
  total_entities: number;
  shown_entities: number;
}

export interface CitationGraph {
  nodes: {
    id: string;
    type: "library" | "external";
    title: string;
    authors: string | null;
    year: number | null;
    doi: string | null;
    cited_by: number;
    cites: number;
  }[];
  edges: { source: string; target: string }[];
  reference_count: number;
}

export type ItemType =
  "paper" | "note" | "review" | "gap" | "question" | "chat" | "comparison";

export interface ProjectSummary {
  id: string;
  title: string;
  description: string | null;
  status: "active" | "archived";
  created_at: string;
  updated_at: string | null;
  item_count: number;
  task_count: number;
  tasks_done: number;
}

export interface Project extends ProjectSummary {
  items: {
    id: string;
    item_type: ItemType;
    item_id: string;
    title: string;
    link_id: string;
  }[];
  tasks: { id: string; title: string; done: boolean; created_at: string }[];
}

export type NoteKind = "note" | "highlight" | "idea" | "hypothesis";

export interface Note {
  id: string;
  title: string;
  content: string;
  kind: NoteKind;
  paper_id: string | null;
  page: number | null;
  links: { type: string; id: string; label: string }[];
  created_at: string;
  updated_at: string | null;
}

export interface Bookmark {
  id: string;
  paper_id: string;
  paper_title: string;
  page: number | null;
  label: string | null;
  created_at: string;
}

export interface ReadingItem {
  id: string;
  paper_id: string;
  paper_title: string;
  paper_authors: string | null;
  paper_year: number | null;
  status: "to_read" | "reading" | "done";
  created_at: string;
}

export interface DayValue {
  date: string;
  value: number;
}

export interface NameCount {
  name: string;
  count: number;
}

export interface Insights {
  frequent_topics: string[];
  suggested_topics: string[];
  suggested_reading: {
    title: string;
    authors: string | null;
    year: number | null;
    doi: string | null;
    cited_by: number;
  }[];
  favorite_authors: NameCount[];
}

interface Recent {
  id: string;
  created_at: string;
}

export interface Dashboard {
  stats: Record<
    | "papers"
    | "papers_ready"
    | "papers_processing"
    | "papers_failed"
    | "ai_queries"
    | "collections"
    | "reviews"
    | "comparisons"
    | "projects"
    | "notes"
    | "research_gaps"
    | "reading_seconds"
    | "storage_bytes",
    number
  >;
  activity: Record<"uploads" | "reading_seconds" | "ai_queries", DayValue[]>;
  topics: NameCount[];
  recent_papers: (Recent & {
    title: string;
    authors: string | null;
    year: number | null;
    processing_status: PaperStatus;
  })[];
  recent_chats: (Recent & { title: string | null })[];
  recent_reviews: (Recent & { title: string | null; status: RunStatus })[];
  recent_searches: (Recent & { query: string })[];
  insights: Insights;
}

export interface Analytics {
  days: number;
  reading_seconds: DayValue[];
  uploads: DayValue[];
  ai_queries: DayValue[];
  ai_usage: {
    feature: string;
    requests: number;
    avg_latency_ms: number;
    failures: number;
  }[];
  publication_years: NameCount[];
  topics: NameCount[];
  methods: NameCount[];
  datasets: NameCount[];
  authors: NameCount[];
  most_read: { paper_id: string; title: string; seconds: number }[];
  recent_searches: { query: string; result_count: number | null; created_at: string }[];
  insights: Insights;
}

export interface AdminMetrics {
  health: Record<string, string>;
  queue_length: number | null;
  jobs: { by_status: Record<string, number>; avg_duration_seconds: number };
  storage: { files: number; bytes: number };
  ai: {
    provider: string;
    last_7_days: {
      provider: string;
      model: string;
      requests: number;
      avg_latency_ms: number;
      failures: number;
    }[];
  };
  users: { total: number; active: number; new_7_days: number };
  papers: { total: number; new_24_hours: number };
  errors: {
    time: string | null;
    source: string;
    request_id: string | null;
    error: string;
  }[];
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string | null;
  role: "user" | "admin";
  is_active: boolean;
  created_at: string;
  paper_count: number;
}
