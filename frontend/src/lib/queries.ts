import {
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryKey,
} from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { toast } from "sonner";
import { api, errorMessage } from "./api";
import { useAuth } from "./auth";
import type {
  AiStatus,
  Collection,
  Job,
  NameCount,
  Page,
  Paper,
  PaperDetail,
  PaperStatus,
  ProjectSummary,
  RunStatus,
  User,
} from "./types";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 20_000,
      retry: (count, error) => {
        const status = isAxiosError(error) ? error.response?.status : undefined;
        return count < 2 && (status === undefined || status >= 500);
      },
    },
  },
});

/** Query keys start with the name of what they hold, so that changes can drop them. */
export function useApi<T>(
  key: QueryKey,
  path: string,
  options: {
    params?: Record<string, unknown>;
    enabled?: boolean;
    keepPrevious?: boolean;
    /** Never start from a copy: for data that is edited in place. */
    fresh?: boolean;
    refetchInterval?: (data: T | undefined) => number | false;
  } = {},
) {
  return useQuery<T>({
    queryKey: options.params ? [...key, options.params] : key,
    queryFn: async ({ signal }) =>
      (await api.get<T>(path, { params: options.params, signal })).data,
    enabled: options.enabled,
    ...(options.fresh && { gcTime: 0 }),
    placeholderData: options.keepPrevious ? (previous) => previous : undefined,
    refetchInterval: options.refetchInterval
      ? (query) => options.refetchInterval!(query.state.data)
      : undefined,
  });
}

/** A change on the server: reports errors, then refreshes everything it touched. */
export function useAction<TInput = void, TResult = unknown>(
  run: (input: TInput) => Promise<TResult>,
  options: {
    touches?: string[];
    success?: string;
    onSuccess?: (result: TResult, input: TInput) => void;
  } = {},
) {
  const client = useQueryClient();
  return useMutation<TResult, unknown, TInput>({
    mutationFn: run,
    onSuccess: (result, input) => {
      for (const key of options.touches ?? []) {
        void client.invalidateQueries({ queryKey: [key] });
      }
      if (options.success) toast.success(options.success);
      options.onSuccess?.(result, input);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
}

// --- Shared queries --------------------------------------------------------------------

export const useMe = () => {
  const signedIn = useAuth((s) => s.accessToken !== null);
  return useApi<User>(["me"], "/users/me", { enabled: signedIn });
};

export const useAiStatus = () => useApi<AiStatus>(["ai-status"], "/users/me/ai-status");

export const usePaper = (id: string) =>
  useApi<PaperDetail>(["papers", "detail", id], `/papers/${id}`, {
    refetchInterval: (paper) =>
      paper && isProcessing(paper.processing_status) ? 2500 : false,
  });

export const usePapers = (params: Record<string, unknown>, enabled = true) =>
  useApi<Page<Paper>>(["papers", "list"], "/papers", {
    params,
    enabled,
    keepPrevious: true,
    refetchInterval: (page) =>
      page?.items.some((p) => isProcessing(p.processing_status)) ? 3000 : false,
  });

export const useJobs = () =>
  useApi<Job[]>(["papers", "jobs"], "/papers/status", {
    refetchInterval: (jobs) =>
      jobs?.some((job) => isProcessing(job.status)) ? 2000 : 60_000,
  });

export const useCollections = () => useApi<Collection[]>(["collections"], "/collections");

export const useTags = () => useApi<NameCount[]>(["papers", "tags"], "/papers/tags");

export const useProjects = () => useApi<ProjectSummary[]>(["projects"], "/projects");

export const useGoogleClientId = () =>
  useApi<{ google_client_id: string | null }>(["providers"], "/auth/providers").data
    ?.google_client_id ?? null;

export const isProcessing = (status: PaperStatus) =>
  status !== "Ready" && status !== "Failed";

export const isRunning = (status: RunStatus) =>
  status !== "completed" && status !== "failed";
