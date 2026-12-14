import { X } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Input } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/format";
import { useAction } from "@/lib/queries";
import type { PaperDetail } from "@/lib/types";

const link = "text-primary-text hover:underline";

export function MetadataPanel({
  paper,
  onEdit,
}: {
  paper: PaperDetail;
  onEdit: () => void;
}) {
  const keywords = paper.keywords
    ?.split(/[,;]/)
    .map((k) => k.trim())
    .filter(Boolean);
  const rows: [string, ReactNode][] = [
    ["Year", paper.year],
    ["Published in", paper.journal ?? paper.conference],
    [
      "DOI",
      paper.doi && (
        <a
          href={`https://doi.org/${paper.doi}`}
          target="_blank"
          rel="noreferrer"
          className={link}
        >
          {paper.doi}
        </a>
      ),
    ],
    [
      "Authors",
      paper.authors?.split(",").map((name, i, all) => (
        <span key={name}>
          <Link
            to={`/library?author=${encodeURIComponent(name.trim())}`}
            className="hover:text-primary-text hover:underline"
          >
            {name.trim()}
          </Link>
          {i < all.length - 1 && ", "}
        </span>
      )),
    ],
    ["Keywords", keywords?.join(", ")],
    [
      "Collections",
      paper.collections.length > 0 &&
        paper.collections.map((c, i) => (
          <span key={c.id}>
            {i > 0 && ", "}
            <Link to={`/collections/${c.id}`} className={link}>
              {c.name}
            </Link>
          </span>
        )),
    ],
    ["Length", paper.page_count && `${paper.page_count} pages`],
    ["File", paper.file_size && formatBytes(paper.file_size)],
    ["Added", formatDate(paper.created_at)],
    ["Text", paper.used_ocr && "Recognised from a scan (OCR)"],
  ];
  return (
    <aside aria-label="Details" className="text-sm">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-[15px]">Details</h2>
        <button type="button" onClick={onEdit} className={link}>
          Edit
        </button>
      </div>
      <dl className="space-y-3">
        {rows.map(
          ([label, value]) =>
            value && (
              <div key={label}>
                <dt className="text-muted">{label}</dt>
                <dd className="[overflow-wrap:anywhere]">{value}</dd>
              </div>
            ),
        )}
      </dl>
      <Tags paper={paper} />
    </aside>
  );
}

function Tags({ paper }: { paper: PaperDetail }) {
  const [text, setText] = useState("");
  const save = useAction((tags: string[]) => api.patch(`/papers/${paper.id}`, { tags }), {
    touches: ["papers"],
  });
  const add = (event: FormEvent) => {
    event.preventDefault();
    if (!text.trim()) return;
    save.mutate([...paper.tags, text.trim()], { onSuccess: () => setText("") });
  };
  return (
    <div className="mt-5">
      <h2 className="mb-2 text-[15px]">Tags</h2>
      {paper.tags.length > 0 && (
        <ul className="mb-2 flex flex-wrap gap-1.5">
          {paper.tags.map((tag) => (
            <li key={tag} className="flex items-center rounded-md bg-card pl-2 text-[13px]">
              <Link
                to={`/library?tag=${encodeURIComponent(tag)}`}
                className="hover:underline"
              >
                {tag}
              </Link>
              <button
                type="button"
                aria-label={`Remove tag ${tag}`}
                className="rounded p-1 text-muted hover:text-ink"
                onClick={() => save.mutate(paper.tags.filter((t) => t !== tag))}
              >
                <X className="size-3" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={add}>
        <Input
          aria-label="Add a tag"
          placeholder="Add a tag"
          maxLength={60}
          className="h-8 text-[13px]"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      </form>
    </div>
  );
}
