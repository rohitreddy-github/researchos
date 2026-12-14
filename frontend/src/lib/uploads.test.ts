import { beforeEach, expect, it, vi } from "vitest";
import { serve } from "@/test/server";
import { useUploads } from "./uploads";

const pdf = (name: string) => new File(["%PDF-"], name, { type: "application/pdf" });
const states = () => useUploads.getState().uploads.map((u) => u.state);

beforeEach(() => useUploads.setState({ uploads: [] }));

it("uploads two files at a time and refuses other types", async () => {
  const waiting: (() => void)[] = [];
  serve({
    "POST /papers": () =>
      new Promise((resolve) => waiting.push(() => resolve({ data: { id: "p1" } }))),
  });
  useUploads
    .getState()
    .add([pdf("a.pdf"), pdf("b.pdf"), pdf("c.pdf"), new File(["x"], "notes.txt")]);
  expect(states()).toEqual(["uploading", "uploading", "waiting", "failed"]);

  await vi.waitFor(() => expect(waiting).toHaveLength(2));
  waiting[0]();
  await vi.waitFor(() =>
    expect(states()).toEqual(["done", "uploading", "uploading", "failed"]),
  );
  useUploads.getState().clearFinished();
  expect(states()).toEqual(["uploading", "uploading"]);
});

it("shows why an upload failed and can try again", async () => {
  let attempts = 0;
  serve({
    "POST /papers": () =>
      (attempts += 1) === 1
        ? { status: 409, data: { detail: "You already have this paper." } }
        : { data: { id: "p1" } },
  });
  useUploads.getState().add([pdf("a.pdf")]);
  await vi.waitFor(() => expect(states()).toEqual(["failed"]));
  const [upload] = useUploads.getState().uploads;
  expect(upload.error).toBe("You already have this paper.");

  useUploads.getState().retry(upload.id);
  await vi.waitFor(() => expect(states()).toEqual(["done"]));
});
