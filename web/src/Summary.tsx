import { outcomes, paired, type Trial } from "./metrics";
export function Summary({ trials, live }: { trials: Trial[]; live: boolean }) {
  const tokens = paired(trials, "usage"),
    time = paired(trials, live ? "elapsedMs" : "us");
  const counts = outcomes(trials);
  const format = (n: number) =>
    live ? (n / 1000).toFixed(2) + " s" : n.toFixed(1) + " µs";
  return (
    <div className="measurements">
      {live &&
      new Set(
        trials
          .flatMap((t) => [t.fresh, t.shared])
          .map((arm) => JSON.stringify([arm.provider, arm.model])),
      ).size > 1 ? (
        <p className="caution">
          Mixed providers or models. Compare runs from one configuration before
          reporting savings.
        </p>
      ) : (
        <div className="metrics">
          {(
            [
              ["Median tokens", tokens, (n: number) => String(n)],
              ["Median latency", time, format],
            ] as const
          ).map(([name, m, fmt]) => (
            <div className="stat" key={name}>
              <b>{name}</b>
              <strong
                className={
                  m?.delta == null
                    ? ""
                    : m.delta > 0
                      ? "increase"
                      : m.delta < 0
                        ? "decrease"
                        : ""
                }
              >
                {m?.label ?? (live ? "Unavailable" : "Local only")}
              </strong>
              <small>
                {m
                  ? fmt(m.fresh) +
                    " → " +
                    fmt(m.shared) +
                    " · " +
                    m.count +
                    (m.count === 1 ? " pair" : " pairs")
                  : live
                    ? "No complete measurements"
                    : "No model calls"}
              </small>
            </div>
          ))}
          <div className="stat">
            <b>Verified reuse</b>
            <strong>
              {counts.reused} / {trials.length}
            </strong>
            <small>
              {counts.hits} recalled · {trials.length - counts.hits} missed
            </small>
          </div>
        </div>
      )}
      <p className="quality">
        {counts.same} matching outputs · {counts.withheld} both withheld ·{" "}
        {counts.differences} different outcomes
      </p>
    </div>
  );
}
