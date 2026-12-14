import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it } from "vitest";
import { useAuth } from "@/lib/auth";
import { user } from "@/test/data";
import { renderApp } from "@/test/render";
import { serve } from "@/test/server";
import Search from "./Search";

const RESULT = {
  paper_id: "p1",
  title: "Attention Is All You Need",
  authors: "Ashish Vaswani",
  year: 2017,
  venue: "NeurIPS",
  tags: [],
  is_favorite: false,
  score: 0.9,
  matches: [
    {
      chunk_id: "c1",
      page: 3,
      section: "Model",
      text: "Attention weights are computed for every pair.",
      semantic: 0.9,
      keyword: 0.4,
    },
  ],
};

const preferences = {
  theme: "system",
  default_year_from: 2015,
  stream_answers: true,
} as const;

beforeEach(() => useAuth.getState().signIn("token", "refresh"));

it("applies the default year, highlights the terms and can drop the filter", async () => {
  const calls = serve({
    "GET /users/me": () => ({ data: user({ preferences }) }),
    "GET /collections": () => ({ data: [] }),
    "GET /papers/tags": () => ({ data: [] }),
    "GET /search/saved": () => ({ data: [] }),
    "GET /search/history": () => ({ data: [] }),
    "POST /search": () => ({
      data: { query: "", total: 1, terms: ["attention"], took_ms: 120, results: [RESULT] },
    }),
  });
  renderApp(<Search />, "/search");
  await userEvent.type(screen.getByRole("searchbox"), "attention{Enter}");
  expect(await screen.findByRole("button", { name: "Page 3" })).toBeVisible();
  expect(screen.getAllByText("Attention").map((e) => e.tagName)).toContain("MARK");
  expect(calls.find((c) => c.path === "/search")?.body).toMatchObject({
    query: "attention",
    filters: { year_from: 2015 },
  });

  await userEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() =>
    expect(calls.filter((c) => c.path === "/search").at(-1)?.body).toMatchObject({
      filters: {},
    }),
  );
  expect(screen.getByTestId("address")).toHaveTextContent("year_from=any");
});
