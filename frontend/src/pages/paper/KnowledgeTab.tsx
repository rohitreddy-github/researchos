import type { ReactNode } from "react";
import { Quote } from "@/components/Evidence";
import { ModeBadge } from "@/components/Status";
import { Badge } from "@/components/ui/Layout";
import type { Evidenced } from "@/lib/types";
import { WithKnowledge, type TabProps } from "./shared";

interface Row extends Evidenced {
  title: ReactNode;
  detail?: string | null;
}

export function KnowledgeTab(props: TabProps) {
  const { paper } = props;
  return (
    <WithKnowledge {...props}>
      {(k) => {
        const groups: [string, Row[]][] = [
          [
            "Methods",
            k.methods.map((m) => ({ ...m, title: m.name, detail: m.description })),
          ],
          [
            "Datasets",
            k.datasets.map((d) => ({ ...d, title: d.name, detail: d.description })),
          ],
          ["Metrics", k.metrics.map((m) => ({ ...m, title: m.name, detail: m.value }))],
          ["Contributions", k.contributions.map((c) => ({ ...c, title: c.description }))],
          ["Limitations", k.limitations.map((c) => ({ ...c, title: c.description }))],
          ["Future work", k.future_work.map((c) => ({ ...c, title: c.description }))],
          [
            "Comparisons made in the paper",
            k.claims.map((c) => ({ ...c, title: `${c.winner} outperforms ${c.loser}` })),
          ],
        ];
        return (
          <div className="space-y-8">
            <div className="flex flex-wrap items-center gap-3 text-sm text-muted">
              <ModeBadge mode={k.profile?.extraction_mode} />
              Open an entry to see the sentence it was taken from.
            </div>
            {groups.map(
              ([name, rows]) =>
                rows.length > 0 && (
                  <section key={name}>
                    <h2 className="mb-1 text-lg">{name}</h2>
                    <ul className="divide-y border-y">
                      {rows.map((row) => (
                        <EvidenceRow key={row.id} row={row} paper={paper} />
                      ))}
                    </ul>
                  </section>
                ),
            )}
            {k.entities.length > 0 && (
              <section>
                <h2 className="mb-2 text-lg">Topics and organizations</h2>
                <ul className="flex flex-wrap gap-1.5">
                  {k.entities.map((entity) => (
                    <li key={entity.id} title={entity.evidence ?? undefined}>
                      <Badge className="px-2.5 py-1 text-[13px] text-ink">
                        {entity.name}
                      </Badge>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        );
      }}
    </WithKnowledge>
  );
}

function EvidenceRow({ row, paper }: { row: Row; paper: { id: string; title: string } }) {
  // Without a model, statements are the sentence itself: no need to show it twice.
  const quoted = row.evidence && row.evidence !== row.title;
  return (
    <li>
      <details className="group">
        <summary className="cursor-pointer py-3 marker:text-muted">
          <span className="font-medium">{row.title}</span>
          {row.detail && <span className="ml-2 text-muted">{row.detail}</span>}
        </summary>
        <div className="animate-appear pb-4 pl-4">
          {row.evidence ? (
            <Quote
              text={quoted ? row.evidence : String(row.title)}
              page={row.page}
              paper={paper}
            />
          ) : (
            <p className="text-sm text-muted">No source sentence was stored.</p>
          )}
        </div>
      </details>
    </li>
  );
}
