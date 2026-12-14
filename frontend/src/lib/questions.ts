/** Questions to start with, also asked when the demo is recorded. */
export const PAPER_QUESTIONS = [
  "What problem does this paper solve?",
  "How does the method work?",
  "Which datasets were used, and what were the results?",
  "What are the limitations?",
  "What future work do the authors suggest?",
];

/** Questions about what is actually in the library. */
export function libraryQuestions(topics: string[]): string[] {
  if (!topics.length) return [];
  const [first, second] = topics;
  return [
    `What do my papers say about ${first}?`,
    second && `How do my papers approach ${second}?`,
    "What limitations do the authors mention?",
    "Which datasets are used, and for what?",
  ].filter(Boolean);
}
