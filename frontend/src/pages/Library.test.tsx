import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";
import { paper } from "@/test/data";
import { renderApp } from "@/test/render";
import { serve, type Call } from "@/test/server";
import Library from "./Library";

const PAPERS = [
  paper(),
  paper({
    id: "p2",
    title: "Broken scan",
    processing_status: "Failed",
    processing_error: "No text.",
  }),
];

function library(items = PAPERS) {
  return serve({
    "GET /collections": () => ({ data: [] }),
    "GET /papers/tags": () => ({ data: [{ name: "nlp", count: 1 }] }),
    "GET /papers": ({ params }: Call) => ({
      data:
        params.q === "nothing" ? { items: [], total: 0 } : { items, total: items.length },
    }),
    "PATCH /papers/p1": () => ({ data: paper({ is_favorite: true }) }),
  });
}

it("lists papers and says why one failed", async () => {
  library();
  renderApp(<Library />);
  expect(
    await screen.findByRole("link", { name: "Attention Is All You Need" }),
  ).toBeVisible();
  expect(screen.getByText("No text.")).toBeVisible();
  expect(screen.getByText("2 papers")).toBeVisible();
});

it("keeps filters in the address and can clear them", async () => {
  library();
  renderApp(<Library />);
  await screen.findByText("2 papers");
  await userEvent.type(screen.getByRole("searchbox"), "nothing");
  expect(await screen.findByText("No matching papers found")).toBeVisible();
  expect(screen.getByTestId("address")).toHaveTextContent("/?q=nothing");

  await userEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  expect(await screen.findByText("2 papers")).toBeVisible();
  expect(screen.getByRole("searchbox")).toHaveValue("");
});

it("invites to upload when the library is empty", async () => {
  library([]);
  renderApp(<Library />);
  expect(
    await screen.findByRole("button", { name: "Upload your first paper" }),
  ).toBeVisible();
});

it("offers to compare two or more selected papers, and marks favorites", async () => {
  const calls = library();
  renderApp(<Library />);
  await userEvent.click(await screen.findByLabelText("Select Attention Is All You Need"));
  expect(screen.getByRole("button", { name: "Compare" })).toBeDisabled();
  await userEvent.click(screen.getByLabelText("Select Broken scan"));
  expect(screen.getByRole("button", { name: "Compare" })).toBeEnabled();

  await userEvent.click(screen.getAllByRole("button", { name: "Add to favorites" })[0]);
  await waitFor(() =>
    expect(calls.find((c) => c.method === "PATCH")?.body).toEqual({ is_favorite: true }),
  );
});
