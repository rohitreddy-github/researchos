import { useMemo, useState } from "react";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { PAPER_QUESTIONS } from "@/lib/questions";
import type { PaperDetail } from "@/lib/types";

export function PaperChat({ paper }: { paper: PaperDetail }) {
  const [session, setSession] = useState<string>();
  const scope = useMemo(() => ({ paper_ids: [paper.id] }), [paper.id]);
  if (paper.processing_status !== "Ready") {
    return <p className="text-muted">You can ask questions once processing is done.</p>;
  }
  return (
    <ChatPanel
      sessionId={session}
      scope={scope}
      onSession={setSession}
      suggestions={PAPER_QUESTIONS}
      intro={
        <p className="max-w-xl text-muted">
          Answers use only this paper. The conversation is also kept in the AI assistant.
        </p>
      }
    />
  );
}
