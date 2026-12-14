import { describe, expect, it } from "vitest";
import { lastSentence, remarkCitations, supportingSentence } from "./citations";

const paragraph = (text: string) => ({
  type: "root",
  children: [{ type: "paragraph", children: [{ type: "text", value: text }] }],
});

function transform(text: string, known: number[]) {
  const tree = paragraph(text);
  remarkCitations(new Set(known))(tree);
  return tree.children[0].children as {
    type: string;
    value?: string;
    url?: string;
    title?: string;
  }[];
}

describe("remarkCitations", () => {
  it("links each marker to its source, with the sentence it supports", () => {
    const nodes = transform("First fact. LoRA freezes the weights [2]. More.", [1, 2]);
    expect(nodes.map((n) => n.type)).toEqual(["text", "link", "text"]);
    expect(nodes[1]).toMatchObject({ url: "#cite-2", title: "LoRA freezes the weights" });
  });

  it("leaves numbers without a source as text", () => {
    expect(transform("An array a[7] and a claim [9].", [1])).toEqual([
      { type: "text", value: "An array a[7] and a claim [9]." },
    ]);
  });

  it("handles several markers for one statement", () => {
    const links = transform("Both agree [1][3].", [1, 3]).filter((n) => n.type === "link");
    expect(links.map((n) => n.url)).toEqual(["#cite-1", "#cite-3"]);
    expect(links[1].title).toBe("Both agree");
  });
});

describe("supportingSentence", () => {
  const passage =
    "We study translation. The Transformer reaches 28.4 BLEU on WMT 2014. Training took days.";

  it("finds the sentence that shares the most words", () => {
    expect(supportingSentence(passage, "The Transformer scored 28.4 BLEU")).toBe(
      "The Transformer reaches 28.4 BLEU on WMT 2014.",
    );
  });

  it("marks nothing when only one word is shared", () => {
    expect(supportingSentence(passage, "Protein translation folding")).toBeNull();
    expect(supportingSentence(passage, "")).toBeNull();
  });
});

it("lastSentence keeps decimals together", () => {
  expect(lastSentence("One. It reached 28.4 BLEU")).toBe("It reached 28.4 BLEU");
});
