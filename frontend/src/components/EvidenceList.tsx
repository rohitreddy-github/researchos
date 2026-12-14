import type { GapEvidence } from "@/lib/types";
import { Quote } from "./Evidence";

/** Sentences from several papers, each with its source. */
export const EvidenceList = ({ evidence }: { evidence: GapEvidence[] }) => (
  <ul className="space-y-4">
    {evidence.map((item, i) => (
      <li key={i}>
        <Quote
          showTitle
          text={item.text}
          page={item.page}
          paper={{ id: item.paper_id, title: item.title }}
        />
      </li>
    ))}
  </ul>
);
