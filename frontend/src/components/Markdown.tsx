import "katex/dist/katex.min.css";
import { memo, useMemo, useRef, type ComponentProps } from "react";
import ReactMarkdown, { type Options } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { CITE_PREFIX, remarkCitations } from "@/lib/citations";
import { cn } from "@/lib/cn";
import { CopyButton } from "./CopyButton";

export interface CiteSelection {
  number: number;
  statement: string;
}

interface MarkdownProps {
  children: string;
  className?: string;
  /** Numbers that have a source. Other [n] markers stay plain text. */
  citations?: number[];
  active?: number | null;
  onCite?: (selection: CiteSelection) => void;
}

export const Markdown = memo(function Markdown({
  children,
  className,
  citations,
  active,
  onCite,
}: MarkdownProps) {
  const known = citations?.join(",") ?? "";
  const remarkPlugins = useMemo<Options["remarkPlugins"]>(() => {
    const numbers = new Set(known ? known.split(",").map(Number) : []);
    return [
      remarkGfm,
      [remarkMath, { singleDollarTextMath: true }],
      [remarkCitations, numbers],
    ];
  }, [known]);

  return (
    <div className={cn("prose-paper", className)}>
      <ReactMarkdown
        remarkPlugins={remarkPlugins}
        rehypePlugins={[rehypeKatex]}
        components={{
          a: ({ href = "", title, children: content }) => {
            if (!href.startsWith(CITE_PREFIX)) {
              return (
                <a href={href} title={title} target="_blank" rel="noreferrer">
                  {content}
                </a>
              );
            }
            const number = Number(href.slice(CITE_PREFIX.length));
            return (
              <CiteMark
                number={number}
                active={active === number}
                onClick={() => onCite?.({ number, statement: title ?? "" })}
              />
            );
          },
          pre: CodeBlock,
          table: ({ children: rows }) => (
            <div className="overflow-x-auto">
              <table>{rows}</table>
            </div>
          ),
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
});

function CiteMark({
  number,
  active,
  onClick,
}: {
  number: number;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={`Show source ${number}`}
      aria-pressed={active}
      className={cn(
        "mx-0.5 inline-flex h-[1.35em] min-w-[1.35em] items-center justify-center rounded px-1 align-[0.15em] text-[0.72em] font-semibold tabular-nums leading-none no-underline transition-colors",
        active ? "bg-marker text-ink" : "bg-primary-soft text-primary-text hover:bg-marker",
      )}
    >
      {number}
    </button>
  );
}

function CodeBlock(props: ComponentProps<"pre">) {
  const ref = useRef<HTMLPreElement>(null);
  return (
    <div className="relative">
      <pre ref={ref}>{props.children}</pre>
      <CopyButton
        label="Copy code"
        text={() => ref.current?.innerText ?? ""}
        className="absolute right-1.5 top-1.5 size-8"
      />
    </div>
  );
}
