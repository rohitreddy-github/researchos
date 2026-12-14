import { create } from "zustand";

interface PdfState {
  paper: { id: string; title: string } | null;
  page: number;
  show: (paper: { id: string; title: string }, page?: number | null) => void;
  close: () => void;
}

/** Any quoted passage can open the PDF on its page. */
export const usePdf = create<PdfState>()((set) => ({
  paper: null,
  page: 1,
  show: ({ id, title }, page) => set({ paper: { id, title }, page: page ?? 1 }),
  close: () => set({ paper: null }),
}));
