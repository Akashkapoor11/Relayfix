"""Summarize a live comparisons.json export. No provider credentials needed."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

from contracts import Trial


def summarize(data, input_rate=None, output_rate=None):
    if data.get("mode") != "live":
        raise ValueError(
            "Live export required. Sandbox timings cannot measure AI savings."
        )
    trials = [Trial.model_validate(row) for row in data["trials"]]
    if not trials:
        raise ValueError("Empty export")
    if (input_rate is None) != (output_rate is None) or any(
        not math.isfinite(n) or n < 0
        for n in (input_rate, output_rate)
        if n is not None
    ):
        raise ValueError(
            "Provide both nonnegative model prices per million tokens or omit both."
        )
    arms = [run for t in trials for run in (t.fresh, t.shared)]
    models = {r.model for r in arms}
    if (
        len(models) != 1
        or None in models
        or len({r.runId for r in arms}) != len(arms)
        or any(t.fresh.recalled for t in trials)
    ):
        raise ValueError("Use unique runs with one model and a fresh control.")

    def paired(metric):
        vals = [(metric(t.fresh), metric(t.shared)) for t in trials]
        complete = [(a, b) for a, b in vals if a is not None and b is not None]
        if not complete:
            return {"pairs": 0}
        return dict(
            pairs=len(complete),
            freshMedian=median(a for a, b in complete),
            sharedMedian=median(b for a, b in complete),
            medianPairedSaving=median(a - b for a, b in complete),
        )

    def cost(r):
        if (
            input_rate is not None
            and r.prompt_tokens is not None
            and r.completion_tokens is not None
        ):
            return (
                input_rate * r.prompt_tokens + output_rate * r.completion_tokens
            ) / 1e6

    return dict(
        model=arms[0].model,
        completedPairs=len(trials),
        distinctTickets=len({t.ticket for t in trials}),
        sharedOutcomes=dict(Counter(t.shared.status for t in trials)),
        freshOutcomes=dict(Counter(t.fresh.status for t in trials)),
        recallMisses=sum(not t.shared.recalled for t in trials),
        identicalNonemptyOutputs=sum(
            t.fresh.output is not None and t.fresh.output == t.shared.output
            for t in trials
        ),
        bothWithheld=sum(
            t.fresh.output is None and t.shared.output is None for t in trials
        ),
        disagreements=sum(t.fresh.output != t.shared.output for t in trials),
        milliseconds=paired(lambda r: r.elapsedMs),
        tokens=paired(lambda r: r.usage),
        steps=paired(lambda r: len(r.trace)),
        modelCalls=paired(lambda r: r.modelCalls),
        estimatedModelUSD=paired(cost),
        inputUSDPerMillion=input_rate,
        outputUSDPerMillion=output_rate,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--input-rate", type=float)
    parser.add_argument("--output-rate", type=float)
    args = parser.parse_args()
    print(
        json.dumps(
            summarize(
                json.loads(args.export.read_text(encoding="utf-8")),
                args.input_rate,
                args.output_rate,
            ),
            indent=2,
        )
    )
