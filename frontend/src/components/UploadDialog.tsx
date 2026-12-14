import { AlertTriangle, Check, FileUp, RotateCcw } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { cn } from "@/lib/cn";
import { DEMO } from "@/lib/demo";
import { formatBytes } from "@/lib/format";
import { isProcessing, useJobs } from "@/lib/queries";
import { useUploads, type Upload } from "@/lib/uploads";
import { Button, IconButton } from "./ui/Button";
import { Dialog } from "./ui/Dialog";
import { Progress } from "./ui/Layout";

export function UploadDialog() {
  const { open, setOpen, uploads, add, clearFinished } = useUploads();
  const [dragging, setDragging] = useState(false);

  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
      title="Upload papers"
      description={
        DEMO
          ? "This demo cannot read new papers. Run ResearchOS on your computer to use your own."
          : "PDF files. Title, authors, year and references are read from the paper."
      }
    >
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          add(e.dataTransfer.files);
        }}
        className={cn(
          "flex cursor-pointer flex-col items-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors focus-within:border-primary hover:bg-card",
          dragging && "border-primary bg-primary-soft",
        )}
      >
        <FileUp aria-hidden className="mb-3 size-7 text-muted" strokeWidth={1.5} />
        <span className="font-medium">Drop PDFs here, or browse your files</span>
        <span className="mt-1 text-sm text-muted">You can add several at once</span>
        <input
          type="file"
          accept="application/pdf,.pdf"
          multiple
          className="sr-only"
          aria-label="Choose PDF files"
          onChange={(e) => {
            if (e.target.files) add(e.target.files);
            e.target.value = "";
          }}
        />
      </label>

      {uploads.length > 0 && (
        <>
          <ul className="mt-4 divide-y" aria-label="Uploads">
            {uploads.map((upload) => (
              <UploadRow key={upload.id} upload={upload} />
            ))}
          </ul>
          <div className="mt-3 flex justify-between">
            <Button variant="ghost" size="sm" onClick={clearFinished}>
              Clear finished
            </Button>
            <Button size="sm" onClick={() => setOpen(false)}>
              Close
            </Button>
          </div>
        </>
      )}
    </Dialog>
  );
}

function UploadRow({ upload }: { upload: Upload }) {
  const { retry, setOpen } = useUploads();
  const jobs = useJobs();
  const job = jobs.data?.find((j) => j.paper_id === upload.paperId);
  const processing = job ? isProcessing(job.status) : upload.state === "done";

  let note = "Waiting";
  if (upload.state === "uploading") note = `Uploading, ${upload.progress}%`;
  else if (upload.state === "failed") note = upload.error ?? "The upload failed.";
  else if (upload.state === "done") {
    if (processing) note = job?.stage ?? "Waiting for processing";
    else if (job?.status === "Failed") note = job.error ?? "Processing failed.";
    else note = "Ready";
  }
  const failed = upload.state === "failed" || job?.status === "Failed";
  const ready = upload.state === "done" && job?.status === "Ready";

  return (
    <li className="py-3">
      <div className="flex items-center gap-3">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium">{upload.file.name}</p>
          <p className={cn("text-[13px]", failed ? "text-danger-text" : "text-muted")}>
            {note}
          </p>
        </div>
        <span className="text-[13px] text-muted">{formatBytes(upload.file.size)}</span>
        {ready && <Check aria-hidden className="size-4 text-success-text" />}
        {failed && <AlertTriangle aria-hidden className="size-4 text-danger" />}
        {upload.state === "failed" && (
          <IconButton label={`Retry ${upload.file.name}`} onClick={() => retry(upload.id)}>
            <RotateCcw className="size-4" />
          </IconButton>
        )}
        {upload.paperId && (
          <Link
            to={`/papers/${upload.paperId}`}
            onClick={() => setOpen(false)}
            className="text-sm font-medium text-primary-text hover:underline"
          >
            Open
          </Link>
        )}
      </div>
      {(upload.state === "uploading" || (processing && job)) && (
        <div className="mt-2">
          <Progress
            label={`Progress of ${upload.file.name}`}
            value={upload.state === "uploading" ? upload.progress : (job?.progress ?? 0)}
          />
        </div>
      )}
    </li>
  );
}
