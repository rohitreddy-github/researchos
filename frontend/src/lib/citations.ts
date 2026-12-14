/** Markdown handling of the [1] markers that tie a statement to its sources. */

interface MarkdownNode {
  type: string;
  value?: string;
  url?: string;
  title?: string | null;
  children?: MarkdownNode[];
}

export const CITE_PREFIX = "#cite-";

const BLOCKS = new Set(["paragraph", "heading", "tableCell", "root", "listItem"]);

/** Turns "[1]" into a link to the citation; its title holds the sentence it supports. */
export function remarkCitations(known: ReadonlySet<number>) {
  return (tree: MarkdownNode) => {
    let said = "";

    const visit = (node: MarkdownNode) => {
      if (!node.children) {
        said += node.value ?? "";
        return;
      }
      if (BLOCKS.has(node.type)) said = "";
      node.children = node.children.flatMap((child) => {
        if (child.type === "text") return split(child.value ?? "");
        if (child.type !== "link") visit(child);
        return [child];
      });
    };

    const split = (text: string): MarkdownNode[] => {
      const result: MarkdownNode[] = [];
      let start = 0;
      for (const match of text.matchAll(/\s?\[(\d{1,3})\]/g)) {
        const number = Number(match[1]);
        if (!known.has(number)) continue;
        const plain = text.slice(start, match.index);
        if (plain) result.push({ type: "text", value: plain });
        said += plain;
        start = match.index + match[0].length;
        result.push({
          type: "link",
          url: `${CITE_PREFIX}${number}`,
          title: lastSentence(said),
          children: [{ type: "text", value: String(number) }],
        });
      }
      const rest = text.slice(start);
      if (rest) result.push({ type: "text", value: rest });
      said += rest;
      return result;
    };

    visit(tree);
  };
}

const splitSentences = (text: string) =>
  text.split(/(?<=[.!?])\s+(?=[A-Z0-9“"(])/).filter((s) => s.trim());

export const lastSentence = (text: string) => splitSentences(text).at(-1)?.trim() ?? "";

const words = (text: string) =>
  new Set(text.toLowerCase().match(/[\p{L}\d][\p{L}\d.%-]{2,}/gu) ?? []);

/** The sentence of a passage that shares the most words with a statement. */
export function supportingSentence(passage: string, statement: string): string | null {
  const wanted = words(statement);
  if (!wanted.size) return null;
  let best: string | null = null;
  let bestScore = 1; // a single shared word is a coincidence
  for (const sentence of splitSentences(passage)) {
    const found = words(sentence);
    let shared = 0;
    for (const word of wanted) if (found.has(word)) shared += 1;
    const score = shared / Math.sqrt(Math.max(found.size, 8) / 8);
    if (shared > 1 && score > bestScore) [best, bestScore] = [sentence, score];
  }
  return best;
}
