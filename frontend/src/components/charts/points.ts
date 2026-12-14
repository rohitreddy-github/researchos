import type { DayValue } from "@/lib/types";
import type { Point } from "./SeriesChart";

export const toPoints = (days: DayValue[]): Point[] =>
  days.map(({ date, value }) => ({
    label: new Date(`${date}T00:00:00`).toLocaleDateString("en", {
      month: "short",
      day: "numeric",
    }),
    value,
  }));
