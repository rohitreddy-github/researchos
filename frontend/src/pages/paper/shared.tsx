import type { UseQueryResult } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { EmptyState, Loaded, SkeletonList } from "@/components/ui/Feedback";
import { api } from "@/lib/api";
import { useAction } from "@/lib/queries";
import type { Knowledge, PaperDetail } from "@/lib/types";

export interface TabProps {
  paper: PaperDetail;
  knowledge: UseQueryResult<Knowledge>;
}

/** Shows extracted knowledge, or how to get it when there is none. */
export function WithKnowledge({
  paper,
  knowledge,
  children,
}: TabProps & { children: (knowledge: Knowledge) => ReactNode }) {
  const process = useAction(() => api.post("/papers/reprocess", { paper_id: paper.id }), {
    touches: ["papers"],
    success: "Processing started",
  });
  if (paper.processing_status !== "Ready") {
    return (
      <p className="text-muted">This is available once the paper has been processed.</p>
    );
  }
  return (
    <Loaded query={knowledge} skeleton={<SkeletonList rows={4} />}>
      {(data) =>
        data.profile ? (
          children(data)
        ) : (
          <EmptyState
            icon={Sparkles}
            title="This paper has not been analysed yet"
            action={
              <Button
                variant="primary"
                busy={process.isPending}
                onClick={() => process.mutate()}
              >
                Process again
              </Button>
            }
          >
            It was added by an older version. Process it again to extract its methods,
            datasets and findings.
          </EmptyState>
        )
      }
    </Loaded>
  );
}
