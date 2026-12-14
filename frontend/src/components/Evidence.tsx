import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { supportingSentence } from "@/lib/citations";
import { cn } from "@/lib/cn";
import { byline } from "@/lib/format";
import { usePdf } from "@/lib/pdf";
import { HighlightSentence } from "./Highlight";
import type { CiteSelection } from "./Markdown";

export interface Source {
  number: number;
  paper_id: string;
  title: string;
  authors: string | null;
  year: number | null;
  passages: { page: number | null; section?: string | null; text: string }[];
}

/** Opens the PDF where a quote was found. */
export function PageLink({
  paper,
  page,
  className,
}: {
  paper: { id: string; title: string };
  page: number | null;
  className?: string;
}) {
  const show = usePdf((s) => s.show);
  return (
    <button
      type="button"
      onClick={() => show(paper, page)}
      className={cn("font-medium text-primary-text hover:underline", className)}
    >
      {page ? `Page ${page}` : "Open PDF"}
    </button>
  );
}

/** A sentence from a paper, with a link to its page. */
export function Quote({
  text,
  page,
  paper,
  showTitle,
}: {
  text: string;
  page: number | null;
  paper: { id: string; title: string };
  showTitle?: boolean;
}) {
  return (
    <figure className="text-sm">
      <blockquote className="leading-relaxed">
        <mark>{text}</mark>
      </blockquote>
      <figcaption className="mt-1 flex flex-wrap gap-x-3 text-[13px] text-muted">
        {showTitle && (
          <Link to={`/papers/${paper.id}`} className="hover:text-ink hover:underline">
            {paper.title}
          </Link>
        )}
        <PageLink paper={paper} page={page} />
      </figcaption>
    </figure>
  );
}

/**
 * The sources of a text, in its margin. The selected source is open, with the sentence
 * that supports the statement marked.
 */
export function EvidenceMargin({
  sources,
  selection,
  onSelect,
}: {
  sources: Source[];
  selection: CiteSelection | null;
  onSelect: (selection: CiteSelection | null) => void;
}) {
  const open = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (selection) open.current?.scrollIntoView({ block: "nearest" });
  }, [selection]);

  if (!sources.length) return null;
  return (
    <ol aria-label="Sources" className="divide-y border-y text-sm">
      {sources.map((source) => {
        const active = selection?.number === source.number;
        return (
          <li key={source.number} ref={active ? open : undefined} className="py-2.5">
            <button
              type="button"
              aria-expanded={active}
              onClick={() =>
                onSelect(active ? null : { number: source.number, statement: "" })
              }
              className="flex w-full items-start gap-2.5 text-left"
            >
              <span
                className={cn(
                  "mt-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded px-1 text-xs font-semibold tabular-nums",
                  active ? "bg-marker text-ink" : "bg-primary-soft text-primary-text",
                )}
              >
                {source.number}
              </span>
              <span className="min-w-0">
                <span className={cn("font-medium", !active && "line-clamp-2")}>
                  {source.title}
                </span>
                <span className="block text-[13px] text-muted">{byline(source)}</span>
              </span>
            </button>
            {active && (
              <div className="mt-2 animate-appear space-y-3 pl-[30px]">
                {source.passages.map((passage, i) => (
                  <div key={i}>
                    <p className="max-h-72 overflow-y-auto text-[13px] leading-relaxed text-muted">
                      <HighlightSentence
                        text={passage.text}
                        sentence={
                          selection.statement
                            ? supportingSentence(passage.text, selection.statement)
                            : null
                        }
                      />
                    </p>
                    <div className="mt-1.5 flex gap-4 text-[13px]">
                      <PageLink
                        paper={{ id: source.paper_id, title: source.title }}
                        page={passage.page}
                      />
                      {passage.section && (
                        <span className="text-muted">{passage.section}</span>
                      )}
                    </div>
                  </div>
                ))}
                <Link
                  to={`/papers/${source.paper_id}`}
                  className="block text-[13px] font-medium text-primary-text hover:underline"
                >
                  Open paper
                </Link>
              </div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
