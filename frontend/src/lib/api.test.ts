import { AxiosError } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { eventStream, serve } from "@/test/server";
import { api, errorMessage, streamEvents } from "./api";
import { useAuth } from "./auth";

const onlyWith = (token: string) => (call: { token: string | null }) =>
  call.token === token ? { data: "ok" } : { status: 401, data: { detail: "Expired" } };

describe("an expired session", () => {
  beforeEach(() => useAuth.getState().signIn("old", "refresh-1"));

  it("is renewed once for all waiting requests, which are then repeated", async () => {
    const calls = serve({
      "GET /a": onlyWith("new"),
      "GET /b": onlyWith("new"),
      "POST /auth/refresh": () => ({
        data: { access_token: "new", refresh_token: "refresh-2" },
      }),
    });
    const [a, b] = await Promise.all([api.get("/a"), api.get("/b")]);
    expect([a.data, b.data]).toEqual(["ok", "ok"]);
    expect(calls.filter((c) => c.path === "/auth/refresh")).toHaveLength(1);
    expect(useAuth.getState()).toMatchObject({
      accessToken: "new",
      refreshToken: "refresh-2",
    });
  });

  it("ends when the server rejects the refresh token", async () => {
    serve({
      "GET /a": onlyWith("new"),
      "POST /auth/refresh": () => ({ status: 401, data: { detail: "Invalid" } }),
    });
    await expect(api.get("/a")).rejects.toThrow();
    expect(useAuth.getState().accessToken).toBeNull();
  });

  it("survives a network problem while renewing", async () => {
    serve({
      "GET /a": onlyWith("new"),
      "POST /auth/refresh": () => Promise.reject(new AxiosError("Network Error")),
    });
    await expect(api.get("/a")).rejects.toThrow();
    expect(useAuth.getState().refreshToken).toBe("refresh-1");
  });
});

describe("streamEvents", () => {
  it("reads events that arrive in pieces", async () => {
    const event = 'data: {"type":"token","text":"é"}\n\n';
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          eventStream(
            event.slice(0, 9),
            event.slice(9) + ": ping\n\n",
            'data: {"type":"end"}\n\n',
          ),
        ),
      ),
    );
    const seen: unknown[] = [];
    await streamEvents("/chat", (e) => seen.push(e), { method: "POST", body: {} });
    expect(seen).toEqual([{ type: "token", text: "é" }, { type: "end" }]);
  });

  it("reports the reason of a refusal", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(new Response('{"detail":"Too many requests"}', { status: 429 })),
      ),
    );
    await expect(streamEvents("/chat", () => {})).rejects.toThrow("Too many requests");
  });
});

it("errorMessage never shows technical text", () => {
  expect(errorMessage(new AxiosError("ECONNREFUSED"))).toMatch(/cannot be reached/);
  expect(errorMessage("odd")).toBe("Something went wrong.");
});
