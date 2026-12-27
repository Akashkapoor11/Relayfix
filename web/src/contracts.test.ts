import { expect, it } from "vitest";
import { workspace, measurements, revision } from "./contracts";
const sample = {
  tickets: [
    {
      id: 101,
      topic: "CSV",
      title: "Error",
      body: "Check",
      city: "Pune",
      raw: "x",
      agent: "Atlas",
      version: "v2",
    },
  ],
  runs: {},
  bank: {},
  history: [],
  rev: 0,
  live: false,
  liveAvailable: false,
};
it("accepts a fresh sandbox", () =>
  expect(workspace.parse(sample)).toEqual(sample));
it("rejects a broken starter queue", () =>
  expect(workspace.safeParse({ ...sample, tickets: [] }).success).toBe(false));
it("rejects incorrect revision types", () =>
  expect(revision.safeParse({ rev: "1" }).success).toBe(false));
it("keeps unknown tokens distinct from zero", () =>
  expect(
    measurements.parse([
      {
        ticket: 101,
        arm: "Shared",
        outcome: "Verified",
        steps: 4,
        microseconds: 15,
        tokens: null,
      },
    ])[0].tokens,
  ).toBeNull());
it("rejects incomplete decisions", () =>
  expect(
    workspace.safeParse({ ...sample, runs: { 101: { status: "Verified" } } })
      .success,
  ).toBe(false));
