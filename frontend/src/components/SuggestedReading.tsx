import { shortAuthors } from "@/lib/format";
import type { Insights } from "@/lib/types";

/** Where an outside work can be found: its DOI, or a search for its title. */
const address = (doi: string | null, title: string) =>
  doi
    ? `https://doi.org/${doi}`
    : `https://scholar.google.com/scholar?q=${encodeURIComponent(title)}`;

export function OutsideLink({
  doi,
  title,
  className,
}: {
  doi: string | null;
  title: string;
  className?: string;
}) {
  return (
    <a href={address(doi, title)} target="_blank" rel="noreferrer" className={className}>
      {title}
    </a>
  );
}

/** Works that several papers of the library cite. */
export function SuggestedReading({ works }: { works: Insights["suggested_reading"] }) {
  if (!works.length) {
    return (
      <p className="text-sm text-muted">
        Works that at least two of your papers cite will be listed here.
      </p>
    );
  }
  return (
    <ul className="-my-2 divide-y">
      {works.map((work) => (
        <li key={work.title} className="py-2.5">
          <OutsideLink
            doi={work.doi}
            title={work.title}
            className="line-clamp-2 text-sm font-medium hover:text-primary-text"
          />
          <p className="text-[13px] text-muted">
            {shortAuthors(work.authors)}
            {work.year && `, ${work.year}`}. Cited by {work.cited_by} of your papers
          </p>
        </li>
      ))}
    </ul>
  );
}
