import { ModeBadge } from "@/components/Status";
import { WithKnowledge, type TabProps } from "./shared";

const FIELDS = [
  ["summary", "In short"],
  ["problem", "Problem"],
  ["objective", "Objective"],
  ["methodology", "Method"],
  ["architecture", "Architecture"],
  ["results", "Results"],
] as const;

export function SummaryTab(props: TabProps) {
  return (
    <WithKnowledge {...props}>
      {({ profile }) => {
        const found = FIELDS.filter(([key]) => profile?.[key]);
        return (
          <div className="max-w-3xl space-y-6">
            <ModeBadge mode={profile?.extraction_mode} />
            {found.map(([key, label]) => (
              <section key={key}>
                <h2 className="mb-1.5 text-lg">{label}</h2>
                <p className="whitespace-pre-line leading-7">{profile?.[key]}</p>
              </section>
            ))}
            {found.length === 0 && (
              <p className="text-muted">
                No summary could be taken from the text of this paper.
              </p>
            )}
          </div>
        );
      }}
    </WithKnowledge>
  );
}
