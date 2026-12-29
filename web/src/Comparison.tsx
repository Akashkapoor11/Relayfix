import { decisionSteps } from "./metrics";
import type { State, Run } from "./contracts";
type Trial = NonNullable<State["trials"]>[number];
export function Trace({ run }: { run: Run }) {
  return (
    <ol>
      {run.trace.map(([label, detail], i) => (
        <li key={i}>
          <b>{label}</b>
          <p>{detail}</p>
        </li>
      ))}
    </ol>
  );
}
export function Comparison({ trial, live }: { trial: Trial; live: boolean }) {
  const a = trial.fresh,
    b = trial.shared;
  const verdict = !b.recalled
    ? "Retrieval missed"
    : a.output === null && b.output === null
      ? "Both withheld"
      : a.output === b.output
        ? "Identical verified output"
        : "Different outcomes";
  return (
    <div className="experiment">
      <div className="bar">
        <b>#{trial.ticket} · Memory comparison</b>
        <i
          className={
            verdict === "Identical verified output" ? "Verified" : "Escalated"
          }
        >
          {verdict}
        </i>
      </div>
      <p>
        {live
          ? "Both runs searched Meko. Only the second could use an approved fix."
          : "Local rules · No model calls. Timings are in microseconds."}
      </p>
      <p>
        Approval {trial.originRun.slice(0, 8)} ·{" "}
        {b.recalled
          ? b.rule.code + " from #" + b.rule.source
          : "No approved fix retrieved"}
      </p>
      <div className="arms">
        {[a, b].map((v, i) => (
          <div className="arm" key={v.runId}>
            <small>{i ? "RECALL ENABLED" : "FRESH DIAGNOSIS"}</small>
            <h3>{v.status}</h3>
            <b>{decisionSteps(v.trace)} steps</b> ·{" "}
            {live
              ? v.elapsedMs == null
                ? "Time unavailable"
                : v.elapsedMs + " ms"
              : v.us?.toFixed(1) + " µs"}
            {live && (
              <p>
                {v.usage ?? "Unknown"} tokens · {v.modelCalls ?? "Unknown"}{" "}
                {v.modelCalls === 1 ? "model call" : "model calls"}
              </p>
            )}
            <pre>{v.output ?? v.note}</pre>
            <details>
              <summary>Decision trace</summary>
              <Trace run={v} />
            </details>
          </div>
        ))}
      </div>
    </div>
  );
}
