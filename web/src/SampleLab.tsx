import { useState } from "react";
import { z } from "zod";
const response = z.object({
  checked: z.number(),
  matches: z.number(),
  candidate: z
    .object({ code: z.string(), fix: z.string(), output: z.string() })
    .nullable(),
});
const examples = {
  Delimiter: "id;city;qty\n9067;Agra;03",
  Date: "id,date\n9401,23/08/2026",
  Ambiguous: 'id,city,qty\n42,"Agra, IN",08',
};
export function SampleLab() {
  const [sixDigitIds, setWidth] = useState(false);
  const [raw, setRaw] = useState(examples.Delimiter);
  const [result, show] = useState<z.infer<typeof response>>();
  const [busy, wait] = useState(false);
  const [error, fail] = useState(false);
  function change(text: string) {
    setRaw(text);
    show(undefined);
    fail(false);
  }
  async function check() {
    wait(true);
    fail(false);
    show(undefined);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    try {
      const res = await fetch("/api/sample", {
        method: "POST",
        signal: controller.signal,
        headers: { "Content-Type": "application/json", "X-Relay": "1" },
        body: JSON.stringify({ raw, sixDigitIds }),
      });
      if (!res.ok) throw Error();
      show(response.parse(await res.json()));
    } catch {
      fail(true);
    } finally {
      clearTimeout(timer);
      wait(false);
    }
  }
  return (
    <div className="sample">
      <h2>Try an unlabelled CSV</h2>
      <p>
        Use synthetic data only. The server checks one row against eight rules
        without a ticket category. This test saves nothing and makes no AI
        calls.
      </p>
      <div className="examples">
        {Object.entries(examples).map(([name, value]) => (
          <button
            key={name}
            disabled={busy}
            aria-pressed={raw === value}
            className="secondary"
            onClick={() => {
              setWidth(name === "Ambiguous");
              change(value);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <textarea
        disabled={busy}
        maxLength={1024}
        rows={3}
        aria-label="Synthetic CSV"
        value={raw}
        onChange={(e) => {
          setWidth(false);
          change(e.target.value);
        }}
      />
      <label className="schema">
        <input
          type="checkbox"
          disabled={busy}
          checked={sixDigitIds}
          onChange={(e) => {
            setWidth(e.target.checked);
            change(raw);
          }}
        />{" "}
        This import requires six-digit IDs
      </label>
      <button
        className="primary"
        disabled={!raw.trim() || busy}
        onClick={check}
      >
        {busy ? "Testing…" : "Test sample"}
      </button>
      <div aria-live="polite">
        {error && <p>Sample check failed. Try again.</p>}
        {result && (
          <div className={"out " + (result.candidate ? "" : "fail")}>
            <b>
              {result.matches} of {result.checked} rules passed
            </b>
            {result.candidate ? (
              <>
                <h3>
                  {result.candidate.code} · {result.candidate.fix}
                </h3>
                <pre>{result.candidate.output}</pre>
              </>
            ) : (
              <p>
                {result.matches
                  ? "Multiple rules passed. Send for review."
                  : "No compatible rule. Send for review."}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
