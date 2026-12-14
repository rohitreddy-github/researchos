import { useInfiniteQuery } from "@tanstack/react-query";
import { BookmarkPlus, Clock, SearchX, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { PageLink } from "@/components/Evidence";
import { HighlightTerms } from "@/components/Highlight";
import { FavoriteButton } from "@/components/PaperRow";
import { Button, IconButton } from "@/components/ui/Button";
import { EmptyState, ErrorState, SkeletonList } from "@/components/ui/Feedback";
import { Input, Select } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";
import { YearInput } from "@/components/YearInput";
import { api } from "@/lib/api";
import { byline, plural } from "@/lib/format";
import { useTitle } from "@/lib/hooks";
import { useAction, useApi, useCollections, useMe, useTags } from "@/lib/queries";
import type {
  Filters,
  SavedSearch,
  SearchHistoryItem,
  SearchResponse,
  SearchResult,
} from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const PAGE_SIZE = 10;
const TEXT_FILTERS = ["author", "venue", "topic", "tag", "collection_id"] as const;
const FILTER_KEYS = [...TEXT_FILTERS, "year_from", "year_to", "favorite"] as const;

type Url = Record<string, string | undefined>;

function toFilters(url: Url, defaultYear: number | null): Filters {
  const filters: Filters = {};
  for (const key of TEXT_FILTERS) if (url[key]) filters[key] = url[key];
  // "any" switches the default year of the settings off.
  const from = url.year_from ?? defaultYear?.toString();
  if (from && from !== "any") filters.year_from = Number(from);
  if (url.year_to) filters.year_to = Number(url.year_to);
  if (url.favorite) filters.favorite = true;
  return filters;
}

export default function Search() {
  const me = useMe();
  const [url, setUrl] = useUrlState();
  const q = url.q?.trim() ?? "";
  useTitle(q ? `${q}, search` : "Search");
  const defaultYear = me.data?.preferences.default_year_from ?? null;
  const filters = useMemo(() => toFilters(url, defaultYear), [url, defaultYear]);

  const search = useInfiniteQuery({
    queryKey: ["search", q, filters],
    enabled: Boolean(q) && me.isFetched,
    initialPageParam: 0,
    queryFn: async ({ pageParam, signal }) => {
      const body = { query: q, filters, limit: PAGE_SIZE, offset: pageParam };
      return (await api.post<SearchResponse>("/search", body, { signal })).data;
    },
    getNextPageParam: (last, pages) => {
      const shown = pages.reduce((n, p) => n + p.results.length, 0);
      return last.results.length && shown < last.total ? shown : undefined;
    },
    staleTime: 60_000,
  });
  const first = search.data?.pages[0];

  return (
    <>
      <PageHeader
        title="Search"
        description="Finds passages by meaning as well as by the exact words."
      />
      <SearchBox
        key={q}
        q={q}
        onSearch={(value) => setUrl({ q: value }, { replace: false })}
      />
      <SearchFilters url={url} filters={filters} set={setUrl} />

      {!q ? (
        <Starting />
      ) : search.error ? (
        <ErrorState error={search.error} retry={() => void search.refetch()} />
      ) : !first ? (
        <div className="mt-6">
          <SkeletonList rows={4} className="h-32" />
        </div>
      ) : first.total === 0 ? (
        <EmptyState icon={SearchX} title="No matching papers found">
          Try other words or fewer filters. Only papers that are fully processed can be
          found.
        </EmptyState>
      ) : (
        <>
          <div className="mt-5 flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
            <p role="status">
              {plural(first.total, "paper")} in {(first.took_ms / 1000).toFixed(1)} s
            </p>
            <SaveSearch query={q} filters={filters} />
          </div>
          <ol className="divide-y">
            {search.data?.pages.map((page) =>
              page.results.map((result) => (
                <Result key={result.paper_id} result={result} terms={page.terms} />
              )),
            )}
          </ol>
          {search.hasNextPage && (
            <div className="mt-4 text-center">
              <Button
                busy={search.isFetchingNextPage}
                onClick={() => void search.fetchNextPage()}
              >
                Show more
              </Button>
            </div>
          )}
        </>
      )}
    </>
  );
}

function SearchBox({ q, onSearch }: { q: string; onSearch: (q: string) => void }) {
  const [text, setText] = useState(q);
  return (
    <form
      role="search"
      className="flex gap-2"
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        if (text.trim()) onSearch(text.trim());
      }}
    >
      <Input
        type="search"
        aria-label="Search in your papers"
        placeholder="For example: attention for long documents"
        className="h-11 text-base"
        maxLength={500}
        autoFocus={!q}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Button type="submit" variant="primary" className="h-11">
        Search
      </Button>
    </form>
  );
}

function SearchFilters({
  url,
  filters,
  set,
}: {
  url: Url;
  filters: Filters;
  set: (changes: Record<string, string | null>) => void;
}) {
  const collections = useCollections();
  const tags = useTags();
  const active = Object.keys(filters).length > 0;
  return (
    <div className="mt-3 flex flex-wrap gap-2">
      <YearInput
        label="From year"
        value={filters.year_from?.toString()}
        set={(v) => set({ year_from: v || "any" })}
      />
      <YearInput
        label="To year"
        value={url.year_to}
        set={(v) => set({ year_to: v || null })}
      />
      <LazyInput
        label="Author"
        value={url.author}
        set={(v) => set({ author: v || null })}
      />
      <LazyInput label="Venue" value={url.venue} set={(v) => set({ venue: v || null })} />
      <LazyInput label="Topic" value={url.topic} set={(v) => set({ topic: v || null })} />
      {Boolean(tags.data?.length) && (
        <Select
          aria-label="Tag"
          value={url.tag ?? ""}
          onChange={(e) => set({ tag: e.target.value || null })}
        >
          <option value="">Any tag</option>
          {tags.data?.map((tag) => (
            <option key={tag.name}>{tag.name}</option>
          ))}
        </Select>
      )}
      {Boolean(collections.data?.length) && (
        <Select
          aria-label="Collection"
          value={url.collection_id ?? ""}
          onChange={(e) => set({ collection_id: e.target.value || null })}
        >
          <option value="">Any collection</option>
          {collections.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </Select>
      )}
      <Button
        aria-pressed={Boolean(url.favorite)}
        variant={url.favorite ? "primary" : "secondary"}
        onClick={() => set({ favorite: url.favorite ? null : "true" })}
      >
        Favorites
      </Button>
      {active && (
        <Button
          variant="ghost"
          onClick={() =>
            set({
              ...Object.fromEntries(FILTER_KEYS.map((key) => [key, null])),
              year_from: "any",
            })
          }
        >
          Clear filters
        </Button>
      )}
    </div>
  );
}

/** A text filter that applies on Enter or when it is left. */
function LazyInput({
  label,
  value = "",
  set,
}: {
  label: string;
  value?: string;
  set: (value: string) => void;
}) {
  const apply = (input: HTMLInputElement) => {
    if (input.value.trim() !== value) set(input.value.trim());
  };
  return (
    <Input
      key={value}
      aria-label={label}
      placeholder={label}
      className="w-36"
      defaultValue={value}
      onBlur={(e) => apply(e.currentTarget)}
      onKeyDown={(e) => e.key === "Enter" && apply(e.currentTarget)}
    />
  );
}

function Result({ result, terms }: { result: SearchResult; terms: string[] }) {
  const [all, setAll] = useState(false);
  const paper = { id: result.paper_id, title: result.title };
  const matches = all ? result.matches : result.matches.slice(0, 1);
  return (
    <li className="py-5">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <Link
            to={`/papers/${result.paper_id}`}
            className="text-[17px] font-semibold leading-snug hover:text-primary-text"
          >
            <HighlightTerms text={result.title} terms={terms} />
          </Link>
          <p className="mt-0.5 text-sm text-muted">
            {byline(result)}
            {result.venue && <span className="italic">, {result.venue}</span>}
          </p>
        </div>
        <FavoriteButton paper={{ id: result.paper_id, is_favorite: result.is_favorite }} />
      </div>
      {matches.map((match) => (
        <div key={match.chunk_id} className="mt-2.5 max-w-3xl">
          <p className="line-clamp-4 leading-relaxed">
            <HighlightTerms text={match.text} terms={terms} />
          </p>
          <p className="mt-1 flex gap-4 text-[13px] text-muted">
            <PageLink paper={paper} page={match.page} />
            {match.section}
          </p>
        </div>
      ))}
      {result.matches.length > 1 && (
        <button
          type="button"
          aria-expanded={all}
          className="mt-2 text-[13px] font-medium text-primary-text hover:underline"
          onClick={() => setAll(!all)}
        >
          {all
            ? "Show fewer passages"
            : `Show ${plural(result.matches.length - 1, "more passage", "more passages")}`}
        </button>
      )}
    </li>
  );
}

function SaveSearch({ query, filters }: { query: string; filters: Filters }) {
  const [name, setName] = useState<string | null>(null);
  const save = useAction(
    (value: string) => api.post("/search/saved", { name: value, query, filters }),
    {
      touches: ["saved-searches"],
      success: "Search saved",
      onSuccess: () => setName(null),
    },
  );
  if (name === null) {
    return (
      <Button size="sm" onClick={() => setName(query.slice(0, 120))}>
        <BookmarkPlus aria-hidden className="size-4" /> Save search
      </Button>
    );
  }
  return (
    <form
      className="flex gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (name.trim()) save.mutate(name.trim());
      }}
    >
      <Input
        autoFocus
        aria-label="Name of the saved search"
        className="h-8"
        maxLength={120}
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <Button size="sm" type="submit" variant="primary" busy={save.isPending}>
        Save
      </Button>
      <Button size="sm" variant="ghost" onClick={() => setName(null)}>
        Cancel
      </Button>
    </form>
  );
}

const address = (query: string, filters: Filters | null = null) => {
  const params = new URLSearchParams({ q: query });
  for (const [key, value] of Object.entries(filters ?? {})) {
    if (value !== null && value !== undefined) params.set(key, String(value));
  }
  return `/search?${params}`;
};

/** Before a search: saved searches and what was searched lately. */
function Starting() {
  const saved = useApi<SavedSearch[]>(["saved-searches"], "/search/saved");
  const history = useApi<SearchHistoryItem[]>(["search-history"], "/search/history");
  const { refetch } = history;
  const remove = useAction((id: string) => api.delete(`/search/saved/${id}`), {
    touches: ["saved-searches"],
  });
  const clear = useAction(() => api.delete("/search/history"), {
    touches: ["search-history", "dashboard"],
  });
  // Searches add to the history on the server.
  useEffect(() => void refetch(), [refetch]);

  return (
    <div className="mt-10 grid gap-10 md:grid-cols-2">
      <section>
        <h2 className="mb-2 text-lg">Saved searches</h2>
        {saved.data?.length ? (
          <ul className="divide-y">
            {saved.data.map((item) => (
              <li key={item.id} className="flex items-center gap-2 py-2">
                <Link
                  to={address(item.query, item.filters)}
                  className="min-w-0 flex-1 truncate font-medium hover:text-primary-text"
                >
                  {item.name}
                </Link>
                <IconButton
                  label={`Delete saved search ${item.name}`}
                  className="size-8"
                  onClick={() => remove.mutate(item.id)}
                >
                  <Trash2 className="size-3.5" />
                </IconButton>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted">
            Save a search from its results to run it again later.
          </p>
        )}
      </section>
      <section>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-lg">Recent searches</h2>
          {Boolean(history.data?.length) && (
            <Button size="sm" variant="ghost" onClick={() => clear.mutate()}>
              Clear
            </Button>
          )}
        </div>
        {history.data?.length ? (
          <ul className="divide-y">
            {history.data.slice(0, 10).map((item) => (
              <li key={item.id}>
                <Link
                  to={address(item.query)}
                  className="flex items-center gap-2.5 py-2 hover:text-primary-text"
                >
                  <Clock aria-hidden className="size-4 shrink-0 text-muted" />
                  <span className="truncate">{item.query}</span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted">Nothing searched yet.</p>
        )}
      </section>
    </div>
  );
}
