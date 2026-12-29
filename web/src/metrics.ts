import type { State } from "./contracts";
export type Trial = NonNullable<State["trials"]>[number];

export function currentTrial(trials: Trial[], ticket: number, origin?: string) {
  return origin
    ? trials.find((t) => t.ticket === ticket && t.originRun === origin)
    : undefined;
}

export function median(values: number[]) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

export function paired(trials: Trial[], field: "usage" | "elapsedMs" | "us") {
  const values = trials.flatMap((t) => {
    const a = t.fresh[field],
      b = t.shared[field];
    return a != null && b != null ? [[a, b]] : [];
  });
  if (!values.length) return null;
  const fresh = median(values.map((v) => v[0])),
    shared = median(values.map((v) => v[1]));
  const delta =
    fresh > 0 ? Math.round((1000 * (shared - fresh)) / fresh) / 10 : null;
  return {
    count: values.length,
    fresh,
    shared,
    delta,
    label:
      delta === null
        ? "Zero baseline"
        : (delta > 0 ? "+" : "") + delta.toFixed(1) + "%",
  };
}

export function outcomes(trials: Trial[]) {
  return {
    hits: trials.filter((t) => t.shared.recalled).length,
    reused: trials.filter(
      (t) =>
        t.shared.recalled && t.shared.status === "Reused" && !!t.shared.output,
    ).length,
    same: trials.filter(
      (t) => !!t.fresh.output && t.fresh.output === t.shared.output,
    ).length,
    withheld: trials.filter(
      (t) => t.fresh.output === null && t.shared.output === null,
    ).length,
    differences: trials.filter((t) => t.fresh.output !== t.shared.output)
      .length,
  };
}

export function decisionSteps(trace: [string, string][]) {
  return trace.filter(([label]) => label !== "Meko warning").length;
}
