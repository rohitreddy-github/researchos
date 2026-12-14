import axios, { isAxiosError, type InternalAxiosRequestConfig } from "axios";
import { useAuth } from "./auth";

const API_URL = import.meta.env.VITE_API_URL ?? "/api/v1";

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = useAuth.getState().accessToken;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing: Promise<string | null> | null = null;

/** Exchange the refresh token once, however many requests are waiting for it. */
function refreshSession(): Promise<string | null> {
  refreshing ??= (async () => {
    const { refreshToken, signIn, signOut } = useAuth.getState();
    if (!refreshToken) return null;
    try {
      const { data } = await axios.post(`${API_URL}/auth/refresh`, {
        refresh_token: refreshToken,
      });
      signIn(data.access_token, data.refresh_token);
      return data.access_token as string;
    } catch (error) {
      // Only an explicit rejection ends the session; a network problem does not.
      if (isAxiosError(error) && error.response?.status === 401) {
        const latest = useAuth.getState();
        if (latest.refreshToken !== refreshToken) return latest.accessToken;
        signOut();
      }
      return null;
    }
  })().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

api.interceptors.response.use(undefined, async (error: unknown) => {
  if (!isAxiosError(error) || error.response?.status !== 401 || !error.config) throw error;
  const request = error.config as InternalAxiosRequestConfig & { retried?: boolean };
  if (request.retried || request.url?.startsWith("/auth/")) throw error;
  request.retried = true;
  if (!(await refreshSession())) throw error;
  return api(request);
});

/** A sentence that can be shown to the user. */
export function errorMessage(error: unknown, fallback = "Something went wrong."): string {
  if (isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail;
    if (typeof detail === "string") return detail;
    if (!error.response) return "The server cannot be reached. Check your connection.";
    return fallback;
  }
  return error instanceof Error && error.message ? error.message : fallback;
}

/** Read server-sent events. EventSource cannot send a token or a body. */
export async function streamEvents<T>(
  path: string,
  onEvent: (event: T) => void,
  options: { method?: "GET" | "POST"; body?: unknown; signal?: AbortSignal } = {},
): Promise<void> {
  const send = (token: string | null) =>
    fetch(`${API_URL}${path}`, {
      method: options.method ?? "GET",
      signal: options.signal,
      headers: {
        Accept: "text/event-stream",
        ...(token && { Authorization: `Bearer ${token}` }),
        ...(options.body !== undefined && { "Content-Type": "application/json" }),
      },
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });

  let response = await send(useAuth.getState().accessToken);
  if (response.status === 401) {
    const token = await refreshSession();
    if (token) response = await send(token);
  }
  if (!response.ok || !response.body) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(data?.detail ?? "The server could not answer this request.");
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += value;
    const messages = buffer.split("\n\n");
    buffer = messages.pop() ?? "";
    for (const message of messages) {
      const data = message
        .split("\n")
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).trim())
        .join("\n");
      if (data) onEvent(JSON.parse(data) as T);
    }
  }
}

/** Fetch a file that needs authentication and hand it to the browser. */
export async function download(path: string, fallbackName: string): Promise<void> {
  const response = await api.get<Blob>(path, { responseType: "blob" });
  const header = String(response.headers["content-disposition"] ?? "");
  const name = /filename="([^"]+)"/.exec(header)?.[1] ?? fallbackName;
  const url = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
