import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, ExternalLink } from "lucide-react";
import { useCallback, useEffect } from "react";
import { api, download } from "@/lib/api";
import { usePdf } from "@/lib/pdf";
import { Button } from "./ui/Button";
import { Dialog } from "./ui/Dialog";
import { ErrorState, Skeleton } from "./ui/Feedback";

export function PdfViewer() {
  const { paper, page, close } = usePdf();
  return (
    <Dialog
      open={paper !== null}
      onOpenChange={(open) => !open && close()}
      title={paper?.title ?? "Paper"}
      className="h-[92vh] max-h-none max-w-5xl"
    >
      {paper && <PdfDocument key={paper.id} id={paper.id} page={page} />}
    </Dialog>
  );
}

function PdfDocument({ id, page }: { id: string; page: number }) {
  // The file needs the access token, which an <iframe src> cannot send.
  const file = useQuery({
    queryKey: ["pdf", id],
    queryFn: async () =>
      (await api.get<Blob>(`/papers/${id}/file`, { responseType: "blob" })).data,
    staleTime: Infinity,
    gcTime: 60_000,
  });
  const { data } = file;
  // The address of the file lives exactly as long as the frame that shows it.
  const showFile = useCallback(
    (frame: HTMLIFrameElement | null) => {
      if (!frame || !data) return;
      const url = URL.createObjectURL(data);
      frame.src = `${url}#page=${page}`;
      return () => URL.revokeObjectURL(url);
    },
    [data, page],
  );
  useReadingTime(id);

  if (file.error) {
    return <ErrorState error={file.error} retry={() => void file.refetch()} />;
  }
  if (!data) return <Skeleton className="h-[78vh]" />;
  return (
    <>
      <iframe
        key={page}
        ref={showFile}
        title={`PDF, page ${page}`}
        className="h-[76vh] w-full rounded-lg border bg-card"
      />
      <div className="mt-3 flex justify-end gap-2">
        <Button size="sm" onClick={() => openInTab(data, page)}>
          <ExternalLink aria-hidden className="size-4" /> Open in a new tab
        </Button>
        <Button size="sm" onClick={() => void download(`/papers/${id}/file`, "paper.pdf")}>
          <Download aria-hidden className="size-4" /> Download
        </Button>
      </div>
    </>
  );
}

function openInTab(file: Blob, page: number) {
  const url = URL.createObjectURL(file);
  window.open(`${url}#page=${page}`, "_blank");
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

const REPORT_EVERY = 60;

/** Counts the seconds this paper is open in a visible tab, for the reading statistics. */
function useReadingTime(paperId: string) {
  const client = useQueryClient();
  useEffect(() => {
    let seconds = 0;
    const report = () => {
      if (seconds < 5) return; // opened by mistake
      const spent = seconds;
      seconds = 0;
      void api
        .post(`/papers/${paperId}/reading`, { seconds: spent })
        .then(() => {
          void client.invalidateQueries({ queryKey: ["dashboard"] });
          void client.invalidateQueries({ queryKey: ["analytics"] });
        })
        .catch(() => {});
    };
    const timer = setInterval(() => {
      if (document.visibilityState !== "visible") return;
      seconds += 1;
      if (seconds >= REPORT_EVERY) report();
    }, 1000);
    return () => {
      clearInterval(timer);
      report();
    };
  }, [paperId, client]);
}
