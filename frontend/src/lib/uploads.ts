import { toast } from "sonner";
import { create } from "zustand";
import { api, errorMessage } from "./api";
import { queryClient } from "./queries";
import type { Paper } from "./types";

export interface Upload {
  id: string;
  file: File;
  state: "waiting" | "uploading" | "done" | "failed";
  progress: number;
  error?: string;
  paperId?: string;
}

interface UploadState {
  open: boolean;
  uploads: Upload[];
  setOpen: (open: boolean) => void;
  add: (files: Iterable<File>) => void;
  retry: (id: string) => void;
  clearFinished: () => void;
}

const PARALLEL = 2;
let lastId = 0;

/** Kept outside the dialog, so uploads go on when it is closed. */
export const useUploads = create<UploadState>()((set, get) => {
  const patch = (id: string, changes: Partial<Upload>) =>
    set((s) => ({
      uploads: s.uploads.map((u) => (u.id === id ? { ...u, ...changes } : u)),
    }));

  const next = () => {
    const { uploads } = get();
    const active = uploads.filter((u) => u.state === "uploading").length;
    for (const upload of uploads
      .filter((u) => u.state === "waiting")
      .slice(0, Math.max(0, PARALLEL - active))) {
      void send(upload);
    }
  };

  const send = async ({ id, file }: Upload) => {
    patch(id, { state: "uploading", progress: 0, error: undefined });
    const form = new FormData();
    form.append("file", file);
    try {
      const { data } = await api.post<Paper>("/papers", form, {
        onUploadProgress: ({ loaded, total }) =>
          patch(id, { progress: Math.round((100 * loaded) / (total || file.size || 1)) }),
      });
      patch(id, { state: "done", progress: 100, paperId: data.id });
      toast.success(`Uploaded ${file.name}`);
      void queryClient.invalidateQueries({ queryKey: ["papers"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    } catch (error) {
      patch(id, { state: "failed", error: errorMessage(error, "The upload failed.") });
    } finally {
      next();
    }
  };

  return {
    open: false,
    uploads: [],
    setOpen: (open) => set({ open }),
    add: (files) => {
      const added = Array.from(files, (file): Upload => {
        const isPdf =
          file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
        return {
          id: String((lastId += 1)),
          file,
          state: isPdf ? "waiting" : "failed",
          progress: 0,
          error: isPdf ? undefined : "Only PDF files can be uploaded.",
        };
      });
      set((s) => ({ uploads: [...s.uploads, ...added] }));
      next();
    },
    retry: (id) => {
      patch(id, { state: "waiting" });
      next();
    },
    clearFinished: () =>
      set((s) => ({
        uploads: s.uploads.filter((u) => u.state === "uploading" || u.state === "waiting"),
      })),
  };
});
