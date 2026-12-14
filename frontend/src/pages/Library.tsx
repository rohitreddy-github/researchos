import { Columns3, FileText, FolderPlus, Upload, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AddToCollection } from "@/components/AddToCollection";
import type { PickedPaper } from "@/components/PaperPicker";
import { PaperRow } from "@/components/PaperRow";
import { Button, IconButton } from "@/components/ui/Button";
import { EmptyState, Loaded, SkeletonList } from "@/components/ui/Feedback";
import { Input, Select } from "@/components/ui/Form";
import { PageHeader, Pagination } from "@/components/ui/Layout";
import { YearInput } from "@/components/YearInput";
import { plural } from "@/lib/format";
import { useDebounced, useTitle } from "@/lib/hooks";
import { useCollections, usePapers, useTags } from "@/lib/queries";
import { useUploads } from "@/lib/uploads";
import { useUrlState } from "@/lib/useUrlState";

const PAGE_SIZE = 24;
const FILTERS = [
  "q",
  "status",
  "tag",
  "topic",
  "author",
  "collection_id",
  "favorite",
  "year_from",
  "year_to",
];

export default function Library() {
  useTitle("Library");
  const navigate = useNavigate();
  const openUpload = useUploads((s) => s.setOpen);
  const [url, setUrl] = useUrlState();
  const [text, setText] = useState(url.q ?? "");
  const [selected, setSelected] = useState<PickedPaper[]>([]);
  const [collecting, setCollecting] = useState(false);
  const typed = useDebounced(text.trim());
  const offset = Number(url.offset ?? 0);
  const filtered = FILTERS.some((key) => url[key]);

  useEffect(() => {
    if (typed !== (url.q ?? "")) setUrl({ q: typed || null, offset: null });
    // Only typing may change the address here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [typed]);

  const papers = usePapers({
    ...Object.fromEntries(FILTERS.map((key) => [key, url[key]])),
    sort: url.sort ?? "newest",
    skip: offset,
    limit: PAGE_SIZE,
  });
  const clear = () => {
    setText("");
    setUrl(Object.fromEntries([...FILTERS, "offset"].map((key) => [key, null])));
  };

  return (
    <>
      <PageHeader
        title="Library"
        description={
          papers.data &&
          `${plural(papers.data.total, "paper")}${filtered ? " with these filters" : ""}`
        }
        actions={
          <Button variant="primary" onClick={() => openUpload(true)}>
            <Upload aria-hidden className="size-4" /> Upload papers
          </Button>
        }
      />

      <FilterBar
        text={text}
        onText={setText}
        url={url}
        onFilter={(key, value) => setUrl({ [key]: value || null, offset: null })}
        onClear={filtered ? clear : undefined}
      />

      {selected.length > 0 && (
        <div
          role="region"
          aria-label="Selected papers"
          className="sticky top-16 z-20 mt-4 flex flex-wrap items-center gap-2 rounded-xl border bg-raised px-4 py-2 shadow-lg"
        >
          <span className="mr-auto text-sm font-medium">
            {plural(selected.length, "paper")} selected
          </span>
          <Button
            size="sm"
            disabled={selected.length < 2 || selected.length > 6}
            title="Select two to six papers"
            onClick={() => void navigate("/compare", { state: { papers: selected } })}
          >
            <Columns3 aria-hidden className="size-4" /> Compare
          </Button>
          <Button
            size="sm"
            onClick={() => void navigate("/reviews", { state: { papers: selected } })}
          >
            <FileText aria-hidden className="size-4" /> Write a review
          </Button>
          <Button size="sm" onClick={() => setCollecting(true)}>
            <FolderPlus aria-hidden className="size-4" /> Add to a collection
          </Button>
          <IconButton label="Clear selection" onClick={() => setSelected([])}>
            <X className="size-4" />
          </IconButton>
        </div>
      )}

      <div className="mt-3">
        <Loaded query={papers} skeleton={<SkeletonList rows={6} />}>
          {({ items, total }) =>
            items.length ? (
              <>
                <ul className="divide-y">
                  {items.map((paper) => (
                    <PaperRow
                      key={paper.id}
                      paper={paper}
                      selected={selected.some((p) => p.id === paper.id)}
                      onSelect={(on) =>
                        setSelected((old) =>
                          on
                            ? [...old, { id: paper.id, title: paper.title }]
                            : old.filter((p) => p.id !== paper.id),
                        )
                      }
                    />
                  ))}
                </ul>
                <Pagination
                  offset={offset}
                  limit={PAGE_SIZE}
                  total={total}
                  onChange={(next) => {
                    setUrl({ offset: next ? String(next) : null }, { replace: false });
                    window.scrollTo({ top: 0 });
                  }}
                />
              </>
            ) : filtered ? (
              <EmptyState icon={FileText} title="No matching papers found">
                Try fewer filters, or search inside the papers from the bar at the top.
              </EmptyState>
            ) : (
              <EmptyState
                icon={FileText}
                title="No papers uploaded yet"
                action={
                  <Button variant="primary" onClick={() => openUpload(true)}>
                    Upload your first paper
                  </Button>
                }
              >
                Add a PDF, and its title, authors, references and key findings are filled in
                for you.
              </EmptyState>
            )
          }
        </Loaded>
      </div>

      <AddToCollection
        paperIds={selected.map((p) => p.id)}
        open={collecting}
        onOpenChange={setCollecting}
        onDone={() => setSelected([])}
      />
    </>
  );
}

function FilterBar({
  text,
  onText,
  url,
  onFilter,
  onClear,
}: {
  text: string;
  onText: (text: string) => void;
  url: Record<string, string | undefined>;
  onFilter: (key: string, value: string) => void;
  onClear?: () => void;
}) {
  const collections = useCollections();
  const tags = useTags();
  const favorites = url.favorite === "true";
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Input
        type="search"
        aria-label="Filter by title, author, venue or tag"
        placeholder="Filter by title, author, venue or tag"
        className="min-w-56 flex-1"
        value={text}
        onChange={(e) => onText(e.target.value)}
      />
      <Select
        aria-label="Status"
        value={url.status ?? ""}
        onChange={(e) => onFilter("status", e.target.value)}
      >
        <option value="">Any status</option>
        <option>Ready</option>
        <option>Failed</option>
      </Select>
      {Boolean(tags.data?.length) && (
        <Select
          aria-label="Tag"
          value={url.tag ?? ""}
          onChange={(e) => onFilter("tag", e.target.value)}
        >
          <option value="">Any tag</option>
          {tags.data?.map((tag) => (
            <option key={tag.name} value={tag.name}>
              {tag.name} ({tag.count})
            </option>
          ))}
        </Select>
      )}
      {Boolean(collections.data?.length) && (
        <Select
          aria-label="Collection"
          value={url.collection_id ?? ""}
          onChange={(e) => onFilter("collection_id", e.target.value)}
        >
          <option value="">Any collection</option>
          {collections.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </Select>
      )}
      <YearInput
        label="From year"
        value={url.year_from}
        set={(v) => onFilter("year_from", v)}
      />
      <YearInput label="To year" value={url.year_to} set={(v) => onFilter("year_to", v)} />
      {(["topic", "author"] as const).map(
        (key) =>
          url[key] && (
            <Button
              key={key}
              onClick={() => onFilter(key, "")}
              title={`Remove ${key} filter`}
            >
              {url[key]} <X aria-hidden className="size-3.5" />
            </Button>
          ),
      )}
      <Button
        aria-pressed={favorites}
        variant={favorites ? "primary" : "secondary"}
        onClick={() => onFilter("favorite", favorites ? "" : "true")}
      >
        Favorites
      </Button>
      <Select
        aria-label="Sort"
        value={url.sort ?? "newest"}
        onChange={(e) => onFilter("sort", e.target.value)}
      >
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="title">Title</option>
        <option value="year">Publication year</option>
        <option value="recently_read">Recently read</option>
      </Select>
      {onClear && (
        <Button variant="ghost" onClick={onClear}>
          Clear filters
        </Button>
      )}
    </div>
  );
}
