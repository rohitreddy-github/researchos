import { Fragment, useMemo } from "react";

const escape = (text: string) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Marks every word that starts with one of the search terms. */
export function HighlightTerms({ text, terms }: { text: string; terms: string[] }) {
  const pieces = useMemo(() => {
    const usable = terms.filter((t) => t.length > 1).map(escape);
    if (!usable.length) return [text];
    return text.split(new RegExp(`(\\b(?:${usable.join("|")})\\w*)`, "gi"));
  }, [text, terms]);
  return pieces.map((piece, i) =>
    i % 2 ? <mark key={i}>{piece}</mark> : <Fragment key={i}>{piece}</Fragment>,
  );
}

/** Marks one sentence within a text. */
export function HighlightSentence({
  text,
  sentence,
}: {
  text: string;
  sentence: string | null;
}) {
  const start = sentence ? text.indexOf(sentence) : -1;
  if (!sentence || start < 0) return text;
  return (
    <>
      {text.slice(0, start)}
      <mark>{sentence}</mark>
      {text.slice(start + sentence.length)}
    </>
  );
}
