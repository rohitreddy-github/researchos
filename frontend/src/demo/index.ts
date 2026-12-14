import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Recording } from "./library";
import { createServer } from "./server";

const FILES = import.meta.glob<string>("../../demo/library/*", {
  eager: true,
  query: "?url",
  import: "default",
});
const DAY = 86_400_000;

/** Moves the recorded activity to the days before today. */
export function bringUpToDate(text: string, today = new Date()): string {
  const recorded = Date.parse(/"recorded_on":\s*"([\d-]+)"/.exec(text)![1]);
  const days = Math.floor((today.getTime() - recorded) / DAY);
  return text.replace(/"(\d{4}-\d\d-\d\d)(?=[T"])/g, (found, date: string) => {
    const age = recorded - Date.parse(date);
    if (age < -DAY || age > 366 * DAY) return found; // not activity, such as a publication
    return `"${new Date(Date.parse(date) + days * DAY).toISOString().slice(0, 10)}`;
  });
}

/** Puts the recorded library in the place of the server. */
export function startDemo() {
  const network = window.fetch.bind(window);
  const open = async (name: string) => {
    const address = FILES[`../../demo/library/${name}`];
    return address ? network(address) : new Response(null, { status: 404 });
  };
  let recording: Promise<Recording> | undefined;
  const load = () =>
    (recording ??= open("library.json")
      .then((response) => response.text())
      .then((text) => JSON.parse(bringUpToDate(text)) as Recording));

  const server = createServer(load, open);
  const fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    const request = new Request(input, init);
    return new URL(request.url).pathname.startsWith("/api/")
      ? server(request)
      : network(request);
  };
  window.fetch = fetch;
  api.defaults.adapter = "fetch";
  api.defaults.env = { ...api.defaults.env, fetch };
  useAuth.getState().signIn("demo", "demo");
  // "Sign out" leads back to the first page.
  useAuth.subscribe(({ accessToken }) => {
    if (!accessToken) window.location.assign("/");
  });
}
