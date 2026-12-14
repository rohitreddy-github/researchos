import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { expect, it } from "vitest";
import type { Note } from "@/lib/types";
import { note } from "@/test/data";
import { renderApp } from "@/test/render";
import { serve } from "@/test/server";
import NoteEditor from "./NoteEditor";

const open = () =>
  renderApp(
    <Routes>
      <Route path="/notes/:id" element={<NoteEditor />} />
    </Routes>,
    "/notes/n1",
  );

it("saves by itself and previews the text", async () => {
  let saved = note();
  const calls = serve({
    "GET /notes/n1": () => ({ data: saved }),
    "PATCH /notes/n1": ({ body }) => ({ data: (saved = { ...saved, ...(body as Note) }) }),
  });
  open();
  const text = await screen.findByLabelText("Note, in Markdown");
  expect(screen.getByRole("status")).toHaveTextContent("Saved");
  await userEvent.type(text, " with **strong** words");
  expect(screen.getByRole("status")).toHaveTextContent("Saving");
  expect(screen.getByText("strong").tagName).toBe("STRONG");
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Saved"), {
    timeout: 3000,
  });
  expect(saved.content).toBe("First line with **strong** words");
  expect(calls.filter((c) => c.method === "PATCH")).toHaveLength(1);
});

it("saves the last words when the page is left at once", async () => {
  const calls = serve({
    "GET /notes/n1": () => ({ data: note() }),
    "PATCH /notes/n1": () => ({ data: note() }),
  });
  const { unmount } = open();
  await userEvent.type(await screen.findByLabelText("Title"), "!");
  unmount();
  await waitFor(() =>
    expect(calls.find((c) => c.method === "PATCH")?.body).toMatchObject({
      title: "Ideas!",
    }),
  );
});

it("puts formatting around the selection", async () => {
  serve({
    "GET /notes/n1": () => ({ data: note() }),
    "PATCH /notes/n1": () => ({ data: note() }),
  });
  open();
  const text = await screen.findByLabelText<HTMLTextAreaElement>("Note, in Markdown");
  text.setSelectionRange(0, 5);
  await userEvent.click(screen.getByRole("button", { name: "Bold" }));
  expect(text).toHaveValue("**First** line");
});
