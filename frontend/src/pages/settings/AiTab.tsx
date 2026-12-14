import { Loaded } from "@/components/ui/Feedback";
import { Badge } from "@/components/ui/Layout";
import { useAiStatus } from "@/lib/queries";
import { Section } from "./Section";

export function AiTab() {
  const status = useAiStatus();
  return (
    <Loaded query={status}>
      {(ai) => (
        <>
          <Section
            title="Writing model"
            description="Writes answers, reviews and comparisons from passages in your papers."
          >
            {ai.available ? (
              <>
                <p className="flex items-center gap-2 font-medium">
                  {ai.model} <Badge tone="success">Connected</Badge>
                </p>
                <p className="text-sm text-muted">Provider: {ai.provider}</p>
              </>
            ) : (
              <p>
                No model is connected. Everything still works: answers, reviews and
                comparisons are assembled from sentences in your papers, with their sources.
              </p>
            )}
          </Section>
          <Section title="Search models" description="Run on this server, at no cost.">
            <dl className="space-y-2 text-sm">
              <div>
                <dt className="text-muted">Finds passages by meaning</dt>
                <dd className="font-mono text-[13px]">{ai.embedding_model}</dd>
              </div>
              <div>
                <dt className="text-muted">Orders the results</dt>
                <dd className="font-mono text-[13px]">{ai.reranker ?? "Switched off"}</dd>
              </div>
            </dl>
          </Section>
          <Section title="API keys">
            <p>
              Keys are set on the server, in the <code className="text-[13px]">.env</code>{" "}
              file, so that they never reach the browser. After changing{" "}
              <code className="text-[13px]">LLM_PROVIDER</code>,{" "}
              <code className="text-[13px]">LLM_MODEL</code> or a key, restart the server.
            </p>
          </Section>
        </>
      )}
    </Loaded>
  );
}
