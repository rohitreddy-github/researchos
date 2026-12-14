import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { api } from "@/lib/api";

export interface Call {
  method: string;
  path: string;
  params: Record<string, unknown>;
  body: unknown;
  token: string | null;
}

type Reply = { status?: number; data?: unknown };
type Handler = (call: Call) => Reply | Promise<Reply>;

/**
 * Answers API requests from a table of "METHOD /path" handlers and records them.
 * An unknown request fails the test with a clear message.
 */
export function serve(handlers: Record<string, Handler>): Call[] {
  const calls: Call[] = [];
  const adapter = async (config: InternalAxiosRequestConfig) => {
    const path = (config.url ?? "").replace("/api/v1", "");
    const call: Call = {
      method: (config.method ?? "get").toUpperCase(),
      path,
      params: JSON.parse(JSON.stringify(config.params ?? {})) as Record<string, unknown>,
      body: typeof config.data === "string" ? parse(config.data) : config.data,
      token: config.headers.get("Authorization")?.toString().replace("Bearer ", "") ?? null,
    };
    calls.push(call);
    const handler = handlers[`${call.method} ${path}`];
    if (!handler) throw new Error(`No handler for ${call.method} ${path}`);
    const { status = 200, data = null } = await handler(call);
    const response = { status, data, statusText: "", headers: {}, config };
    if (status >= 400) {
      throw new AxiosError("Request failed", undefined, config, null, response);
    }
    return response;
  };
  api.defaults.adapter = adapter;
  axios.defaults.adapter = adapter;
  return calls;
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

/** A response of server-sent events, cut into the given pieces. */
export const eventStream = (...pieces: string[]) =>
  new Response(
    new ReadableStream({
      start(controller) {
        const encoder = new TextEncoder();
        for (const piece of pieces) controller.enqueue(encoder.encode(piece));
        controller.close();
      },
    }),
  );
