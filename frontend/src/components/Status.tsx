import { AlertTriangle, Loader2 } from "lucide-react";
import { isProcessing, isRunning } from "@/lib/queries";
import type { Level, PaperStatus, RunStatus } from "@/lib/types";
import { Badge, type Tone } from "./ui/Layout";

/** Nothing for papers that are ready: only exceptions deserve attention. */
export function PaperStatusBadge({ status }: { status: PaperStatus }) {
  if (status === "Ready") return null;
  if (isProcessing(status)) {
    return (
      <Badge tone="primary">
        <Loader2 aria-hidden className="animate-spin" />
        {status}
      </Badge>
    );
  }
  return (
    <Badge tone="danger">
      <AlertTriangle aria-hidden />
      Failed
    </Badge>
  );
}

export function RunStatusBadge({ status }: { status: RunStatus }) {
  if (status === "completed") return null;
  if (isRunning(status)) {
    return (
      <Badge tone="primary">
        <Loader2 aria-hidden className="animate-spin" />
        In progress
      </Badge>
    );
  }
  return (
    <Badge tone="danger">
      <AlertTriangle aria-hidden />
      Failed
    </Badge>
  );
}

const LEVELS: Record<Level, Tone> = { High: "success", Medium: "warning", Low: "neutral" };

export const LevelBadge = ({ name, level }: { name: string; level: Level }) => (
  <Badge tone={LEVELS[level]}>
    {level} {name}
  </Badge>
);

/** Tells whether a text was written by a model or assembled from quotes. */
export function ModeBadge({ mode }: { mode: "llm" | "evidence" | null | undefined }) {
  if (!mode) return null;
  return mode === "llm" ? (
    <Badge tone="primary">Written by AI, checked against sources</Badge>
  ) : (
    <Badge>Assembled from the papers, no AI model used</Badge>
  );
}
