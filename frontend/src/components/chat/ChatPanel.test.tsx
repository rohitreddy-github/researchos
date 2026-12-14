import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import { useAuth } from "@/lib/auth";
import { usePdf } from "@/lib/pdf";
import { answer, user } from "@/test/data";
import { renderApp } from "@/test/render";
import { eventStream, serve } from "@/test/server";
import { ChatPanel } from "./ChatPanel";

const event = (data: object) => `data: ${JSON.stringify(data)}\n\n`;
const scope = { paper_ids: ["p1"] };

function Host() {
  const [session, setSession] = useState<string>();
  return (
    <ChatPanel
      sessionId={session}
      scope={scope}
      onSession={setSession}
      suggestions={["What is new?"]}
      intro={<p>Ask away</p>}
    />
  );
}

beforeEach(() => {
  useAuth.getState().signIn("token", "refresh");
  serve({
    "GET /users/me": () => ({ data: user() }),
    "GET /chat/s1": () => ({
      data: {
        session: { id: "s1", title: "BLEU?", created_at: "", updated_at: null },
        messages: [
          { ...answer(), id: "q1", role: "user", content: "BLEU?", citations: [] },
          answer(),
        ],
      },
    }),
  });
});

it("shows the streamed answer and marks the sentence behind a citation", async () => {
  const fetch = vi.fn<typeof window.fetch>(() =>
    Promise.resolve(
      eventStream(
        event({ type: "session", session_id: "s1" }),
        event({ type: "sources", count: 4 }),
        event({ type: "token", text: "The Transformer " }),
        event({ type: "final", message: answer({ suggestions: ["And on WMT 2015?"] }) }),
      ),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  renderApp(<Host />);
  expect(screen.getByText("Ask away")).toBeVisible();

  await userEvent.type(screen.getByLabelText("Your question"), "BLEU?{Enter}");
  const cite = await screen.findByRole("button", { name: "Show source 1" });
  expect(screen.getByRole("heading", { name: "BLEU?" })).toBeVisible();
  expect(screen.getByText("Well supported")).toBeVisible();
  expect(screen.getByRole("button", { name: "And on WMT 2015?" })).toBeVisible();
  const sent = JSON.parse(String(fetch.mock.calls[0][1]?.body)) as object;
  expect(sent).toMatchObject({ question: "BLEU?", paper_ids: ["p1"] });

  await userEvent.click(cite);
  const sources = screen.getByRole("list", { name: "Sources" });
  const marked = within(sources).getByText(/reaches 28.4 BLEU on WMT/);
  expect(marked.tagName).toBe("MARK");

  await userEvent.click(within(sources).getByRole("button", { name: "Page 8" }));
  expect(usePdf.getState()).toMatchObject({ paper: { id: "p1" }, page: 8 });
});

it("keeps the question when the answer fails, so it can be asked again", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() =>
      Promise.resolve(eventStream(event({ type: "error", message: "Model is busy" }))),
    ),
  );
  renderApp(<Host />);
  await userEvent.click(screen.getByRole("button", { name: "What is new?" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Model is busy");
  expect(screen.getByRole("heading", { name: "What is new?" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Ask again" })).toBeEnabled();
});

it("can be stopped", async () => {
  let signal: AbortSignal | null | undefined;
  vi.stubGlobal(
    "fetch",
    vi.fn((_url: string, init: RequestInit) => {
      signal = init.signal;
      return new Promise((_, reject) =>
        init.signal?.addEventListener("abort", () =>
          reject(new DOMException("", "AbortError")),
        ),
      );
    }),
  );
  renderApp(<Host />);
  await userEvent.click(screen.getByRole("button", { name: "What is new?" }));
  await userEvent.click(await screen.findByRole("button", { name: "Stop" }));
  expect(signal?.aborted).toBe(true);
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Ask" })).toBeInTheDocument(),
  );
});
