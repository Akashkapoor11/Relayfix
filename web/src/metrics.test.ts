import { it, expect } from "vitest";
import {
  currentTrial,
  decisionSteps,
  paired,
  outcomes,
  type Trial,
} from "./metrics";
const make = (a: number | null, b: number | null) =>
  ({
    ticket: 102,
    originRun: "id",
    fresh: { usage: a, output: "ok" },
    shared: { usage: b, recalled: true, output: "ok", status: "Reused" },
  }) as Trial;
it("shows increases and reductions once", () => {
  expect(paired([make(100, 120)], "usage")?.label).toBe("+20.0%");
  expect(paired([make(1345, 759)], "usage")?.label).toBe("-43.6%");
  expect(paired([make(0, 1)], "usage")?.delta).toBeNull();
});
it("keeps only complete pairs when calculating both medians", () => {
  expect(
    paired([make(20, 6), make(10, 4), make(null, 999)], "usage"),
  ).toMatchObject({ fresh: 15, shared: 5, count: 2 });
  expect(paired([make(null, 0)], "usage")).toBeNull();
});
it("does not equate output agreement with successful recall", () => {
  const miss = make(1, 1),
    rejected = make(1, 1);
  miss.shared.recalled = false;
  miss.shared.status = "Verified";
  rejected.fresh.output = rejected.shared.output = null;
  rejected.shared.status = "Escalated";
  expect(outcomes([miss, rejected])).toEqual({
    hits: 1,
    reused: 0,
    same: 1,
    withheld: 1,
    differences: 0,
  });
});
it("requires the active approval", () => {
  const t = make(10, 8);
  expect(currentTrial([t], 102, "id")).toBe(t);
  expect(currentTrial([t], 102)).toBeUndefined();
  expect(currentTrial([t], 102, "replacement")).toBeUndefined();
});

it("keeps provider notices in the trace without inflating workflow steps", () => {
  const trace: [string, string][] = [
    ["Context search", "Hit"],
    ["Reused", "Verified copy"],
    ["Meko warning", "memory_extraction_skipped"],
    ["Meko warning", "conversation_search_skipped"],
  ];
  expect(decisionSteps(trace)).toBe(2);
  expect(trace).toHaveLength(4);
});
