"""Summarize a live comparisons.json export. No provider credentials needed."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

from contracts import Trial
from engine import TICKETS, rule, verify


def validate_pair(t):
    ticket = TICKETS.get(t.ticket)
    if (
        not ticket
        or not t.originRun.strip()
        or t.originRun in (t.fresh.runId, t.shared.runId)
    ):
        raise ValueError("Invalid comparison source or ticket")
    expected = rule(ticket)
    for arm in (t.fresh, t.shared):
        if not arm.runId.strip() or arm.ticket not in (None, t.ticket) or arm.human:
            raise ValueError("Expected an automated run for the paired ticket")
        if any(getattr(arm.rule, k) != v for k, v in expected.items() if k != "source"):
            raise ValueError("Rule does not match the ticket")
        if arm.recalled:
            if (
                arm.rule.originRun != t.originRun
                or arm.rule.source == t.ticket
                or arm.rule.source not in TICKETS
            ):
                raise ValueError("Recall must reference the approved source")
            source = TICKETS[arm.rule.source]
            if source["topic"] != ticket["topic"]:
                if not (
                    arm.rule.human
                    and source["topic"] == "Column count"
                    and ticket["topic"] == "Quoted fields"
                ):
                    raise ValueError("Unrelated approval source")
                source = dict(source, topic=ticket["topic"])
            if not verify(source, rule(source))[0]:
                raise ValueError("Unverified source")
        elif arm.rule.source != t.ticket or arm.rule.originRun:
            raise ValueError("A fresh diagnosis must use its own ticket")
        if (
            arm.usage is not None
            and arm.prompt_tokens is not None
            and arm.completion_tokens is not None
            and arm.usage != arm.prompt_tokens + arm.completion_tokens
        ):
            raise ValueError("Inconsistent usage")
        if arm.output is None:
            if arm.status != "Escalated":
                raise ValueError("Missing output without escalation")
        elif (
            arm.status != ("Reused" if arm.recalled else "Verified")
            or arm.output != verify(ticket, expected)[0]
        ):
            raise ValueError("Output or status failed deterministic verification")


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
        or any(not model or not model.strip() for model in models)
        or any(not r.provider or not r.provider.strip() for r in arms)
        or len({r.provider for r in arms}) != 1
        or len({r.runId for r in arms}) != len(arms)
        or any(t.fresh.recalled for t in trials)
    ):
        raise ValueError("Use unique runs with one model and a fresh control.")

    sources = {}
    for trial in trials:
        validate_pair(trial)
        if trial.shared.recalled:
            r = trial.shared.rule
            key = (r.code, r.source, r.approvalId, r.version)
            if sources.setdefault(trial.originRun, key) != key:
                raise ValueError("Contradictory source identity")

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
        **(
            {"incompletePairsRetained": len(data["failedComparisons"])}
            if data.get("failedComparisons")
            else {}
        ),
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
