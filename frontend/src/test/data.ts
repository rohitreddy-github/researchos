import type { ChatMessage, Note, Paper, User } from "@/lib/types";

const created_at = "2026-01-05T10:00:00Z";

export const user = (changes: Partial<User> = {}): User => ({
  id: "u1",
  email: "ada@example.com",
  full_name: "Ada Lovelace",
  avatar: null,
  role: "user",
  is_active: true,
  has_password: true,
  google_connected: false,
  preferences: { theme: "system", default_year_from: null, stream_answers: true },
  created_at,
  ...changes,
});

export const paper = (changes: Partial<Paper> = {}): Paper => ({
  id: "p1",
  title: "Attention Is All You Need",
  abstract: null,
  authors: "Ashish Vaswani, Noam Shazeer",
  journal: null,
  conference: "NeurIPS",
  doi: null,
  year: 2017,
  keywords: null,
  tags: [],
  is_favorite: false,
  processing_status: "Ready",
  processing_error: null,
  file_size: 1000,
  page_count: 15,
  used_ocr: false,
  last_read_at: null,
  created_at,
  updated_at: null,
  ...changes,
});

export const answer = (changes: Partial<ChatMessage> = {}): ChatMessage => ({
  id: "m1",
  session_id: "s1",
  role: "assistant",
  content: "The Transformer reaches 28.4 BLEU [1].",
  citations: [
    {
      number: 1,
      chunk_id: "c1",
      paper_id: "p1",
      title: "Attention Is All You Need",
      authors: "Ashish Vaswani",
      year: 2017,
      page: 8,
      section: "Results",
      text: "We trained for days. The Transformer reaches 28.4 BLEU on WMT 2014.",
      score: 0.9,
    },
  ],
  confidence: 0.8,
  mode: "llm",
  created_at,
  ...changes,
});

export const note = (changes: Partial<Note> = {}): Note => ({
  id: "n1",
  title: "Ideas",
  content: "First line",
  kind: "note",
  paper_id: null,
  page: null,
  links: [],
  created_at,
  updated_at: null,
  ...changes,
});
