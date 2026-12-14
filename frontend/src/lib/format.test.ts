import { expect, it } from "vitest";
import { byline, formatBytes, formatDuration, plural, timeAgo } from "./format";

it("writes numbers with their unit", () => {
  expect(formatBytes(512)).toBe("512 B");
  expect(formatBytes(1_572_864)).toBe("1.5 MB");
  expect(formatDuration(45)).toBe("45 s");
  expect(formatDuration(3720)).toBe("1 h 2 min");
  expect(plural(1, "paper")).toBe("1 paper");
  expect(plural(1200, "paper")).toBe("1,200 papers");
});

it("shortens long author lists", () => {
  expect(byline({ authors: "A, B, C, D", year: 2020 })).toBe("A, B and 2 others, 2020");
  expect(byline({ authors: null, year: null })).toBe("Unknown authors");
});

it("writes recent times relative to now", () => {
  expect(timeAgo(new Date(Date.now() - 2 * 3600_000).toISOString())).toBe("2 hours ago");
  expect(timeAgo(new Date().toISOString())).toBe("just now");
});
