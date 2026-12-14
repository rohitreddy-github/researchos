import { Search, X } from "lucide-react";
import { useState } from "react";
import { byline, plural } from "@/lib/format";
import { usePapers } from "@/lib/queries";
import { useDebounced } from "@/lib/hooks";
import { Checkbox, Input } from "./ui/Form";
import { Loaded, SkeletonList } from "./ui/Feedback";

export interface PickedPaper {
  id: string;
  title: string;
}

/** Choose processed papers from the library. */
export function PaperPicker({
  selected,
  onChange,
  max = 30,
}: {
  selected: PickedPaper[];
  onChange: (papers: PickedPaper[]) => void;
  max?: number;
}) {
  const [text, setText] = useState("");
  const query = useDebounced(text.trim());
  const papers = usePapers({ q: query || undefined, status: "Ready", limit: 50 });
  const ids = new Set(selected.map((p) => p.id));

  return (
    <div>
      {selected.length > 0 && (
        <ul aria-label="Selected papers" className="mb-3 flex flex-wrap gap-2">
          {selected.map((paper) => (
            <li
              key={paper.id}
              className="flex max-w-full items-center gap-1 rounded-lg bg-primary-soft py-1 pl-2.5 pr-1 text-sm text-primary-text"
            >
              <span className="truncate">{paper.title}</span>
              <button
                type="button"
                aria-label={`Remove ${paper.title}`}
                className="rounded p-1 hover:bg-primary/20"
                onClick={() => onChange(selected.filter((p) => p.id !== paper.id))}
              >
                <X className="size-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="relative">
        <Search
          aria-hidden
          className="pointer-events-none absolute left-3 top-3 size-4 text-muted"
        />
        <Input
          type="search"
          aria-label="Find papers by title, author or tag"
          placeholder="Find by title, author or tag"
          className="pl-9"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      </div>
      <div className="mt-2 max-h-72 overflow-y-auto rounded-lg border">
        <Loaded
          query={papers}
          skeleton={<SkeletonList rows={4} className="h-12 rounded-none" />}
        >
          {({ items }) =>
            items.length ? (
              <ul className="divide-y">
                {items.map((paper) => (
                  <li key={paper.id}>
                    <Checkbox
                      className="px-3 py-2.5 hover:bg-card has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-50"
                      checked={ids.has(paper.id)}
                      disabled={!ids.has(paper.id) && selected.length >= max}
                      onChange={(e) =>
                        onChange(
                          e.target.checked
                            ? [...selected, { id: paper.id, title: paper.title }]
                            : selected.filter((p) => p.id !== paper.id),
                        )
                      }
                      label={
                        <>
                          <span className="block text-sm font-medium">{paper.title}</span>
                          <span className="block text-[13px] text-muted">
                            {byline(paper)}
                          </span>
                        </>
                      }
                    />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="p-4 text-sm text-muted">
                {query
                  ? "No processed papers match."
                  : "No processed papers yet. Upload a paper first."}
              </p>
            )
          }
        </Loaded>
      </div>
      <p className="mt-2 text-[13px] text-muted">
        {plural(selected.length, "paper")} selected, up to {max}
      </p>
    </div>
  );
}
