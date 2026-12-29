import { useState } from "react";
import { median } from "./metrics";
import records from "../../docs/pilot-pairs.csv?raw";
import cities from "../../docs/city-results.json";
import t102 from "../../docs/evidence/compare-102.jpg";
import t103 from "../../docs/evidence/compare-103.jpg";
import t107 from "../../docs/evidence/compare-107.jpg";

const traces: Record<string, [string, string]> = {
  "102": [
    t102,
    "Nova reused Atlas’s semicolon rule from #101. The quantity stayed 09.",
  ],
  "103": [
    t103,
    "The semicolon rule found one field instead of three. Both runs escalated. A reviewer then approved RF-02 for quoted cities.",
  ],
  "107": [
    t107,
    "Atlas reused the reviewer’s RF-02 from #103. Both outputs kept Pune, IN in one cell and preserved 05.",
  ],
};
const rows = records
  .trim()
  .split(/\r?\n/)
  .slice(1)
  .map((line) => {
    const [id, status, ...values] = line.split(",");
    return { id, status, values: values.map(Number) };
  });
function medianChange(column: number) {
  const fresh = median(rows.map((r) => r.values[column]));
  const recall = median(rows.map((r) => r.values[column + 1]));
  const delta = (100 * (recall - fresh)) / fresh;
  return (delta > 0 ? "+" : "") + delta.toFixed(1) + "%";
}
const checks = Object.values(cities.checks);
const count = (n: number) => n.toLocaleString("en-US");
const sec = (n: number) => (n / 1000).toFixed(2) + " s";
const measures = ["Tokens", "Server time", "Steps", "Model calls"];

export function Pilot() {
  const [selected, pick] = useState("103");
  const row = rows.find((r) => r.id === selected)!;
  const [image, description] = traces[selected];
  return (
    <details
      className="pilot"
      open={new URLSearchParams(location.search).get("evidence") === "1"}
    >
      <summary>Explore the recorded Meko pilot · 3 paired tickets</summary>
      <p>
        December 2026 · Synthetic tickets with live providers. Both runs
        searched Meko. Only one could reuse approved fixes. These saved results
        stay separate from your workspace.
      </p>
      <div className="examples">
        {rows.map((r) => (
          <button
            key={r.id}
            className="secondary"
            aria-pressed={selected === r.id}
            onClick={() => pick(r.id)}
          >
            Pilot #{r.id}
          </button>
        ))}
      </div>
      <div key={selected} className="pilot-detail">
        <div aria-live="polite">
          <h3>
            {row.status === "matching_csv"
              ? "Matching verified files"
              : "Both runs escalated"}
          </h3>
          <p>{description}</p>
          <table aria-label={"Pilot ticket " + selected}>
            <thead>
              <tr>
                <th>Metric</th>
                <th>Fresh</th>
                <th>Recall</th>
              </tr>
            </thead>
            <tbody>
              {measures.map((name, i) => (
                <tr key={name}>
                  <td>{name}</td>
                  {row.values.slice(i * 2, i * 2 + 2).map((n, j) => (
                    <td key={j}>{i === 1 ? sec(n) : count(n)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            Change in medians across all three pairs • Tokens {medianChange(0)}{" "}
            · Server time {medianChange(2)}. Two pairs produced matching files.
            One required review. Staff time and paid costs were not measured.
          </p>
        </div>
        <a href={image} target="_blank" rel="noreferrer">
          <img
            src={image}
            alt={"Saved decision traces for ticket " + selected}
          />
          Open full trace for #{selected} ↗
        </a>
      </div>
      <h3>Separate offline test · Public city data</h3>
      <p>
        {count(cities.places)} GeoNames records supplied the names and IDs. We
        generated four import cases per record. The local CSV verifier checked
        the cells without ticket labels, Meko or model calls.
      </p>
      <p>
        <b>
          {count(checks.reduce((sum, r) => sum + r.correct, 0))} of{" "}
          {count(checks.reduce((sum, r) => sum + r.tested, 0))} expected
          outcomes
        </b>{" "}
        · Two valid formats, a missing quantity and an unclosed quote. These are
        generated cases, not customer tickets.
      </p>
      <a
        href="https://github.com/Akashkapoor11/Relayfix/blob/main/docs/CITY-CHECK.md"
        target="_blank"
        rel="noreferrer"
      >
        Source, method and reproducible checks ↗
      </a>
    </details>
  );
}
