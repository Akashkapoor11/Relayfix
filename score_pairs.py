"""Summarize a live comparisons.json export. No provider credentials needed."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

from contracts import LiveExport
from engine import TICKETS, rule, verify


MEKO_WARNINGS = {"conversation_search_skipped", "memory_extraction_skipped"}


def decision_trace(arm):
    """Keep provider notices visible without counting them as workflow steps."""
    steps = []
    for label, detail in arm.trace:
        if label == "Meko warning":
            if detail not in MEKO_WARNINGS:
                raise ValueError("Unexpected Meko warning")
        else:
            steps.append((label, detail))
    return steps


def validate_pair(t):
    ticket = TICKETS.get(t.ticket)
    if (
        not ticket
        or t.at <= 0
        or not t.originRun.strip()
        or t.originRun in (t.fresh.runId, t.shared.runId)
    ):
        raise ValueError("Invalid comparison source or ticket")
    expected = rule(ticket)
    for arm in (t.fresh, t.shared):
        if not arm.trace or any(
            not label.strip() or not detail.strip() for label, detail in arm.trace
        ):
            raise ValueError("Missing decision trace")
        steps = decision_trace(arm)
        if not steps or steps[-1][0] != arm.status:
            raise ValueError("Trace outcome does not match the decision")
        if arm.modelCalls != (1 if arm.recalled else 2):
            raise ValueError("Unexpected live model call count")
        if arm.usage is not None and any(
            n is not None and n > arm.usage
            for n in (arm.prompt_tokens, arm.completion_tokens)
        ):
            raise ValueError("Token component exceeds total")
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
    export = LiveExport.model_validate(data)
    trials = export.trials
    failures = export.failedComparisons
    if len({f.requestId for f in failures}) != len(failures) or any(
        f.ticket not in TICKETS
        or not f.originRun.strip()
        or not f.requestId.strip()
        or f.at <= 0
        for f in failures
    ):
        raise ValueError("Invalid comparison failure")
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

    if {r.runId for r in arms} & {t.originRun for t in trials}:
        raise ValueError("Comparison runs cannot serve as published approvals")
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
            freshP95=sorted(a for a, b in complete)[
                math.ceil(0.95 * len(complete)) - 1
            ],
            sharedP95=sorted(b for a, b in complete)[
                math.ceil(0.95 * len(complete)) - 1
            ],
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

    families = {}
    for t in trials:
        ticket = TICKETS[t.ticket]
        expected = verify(ticket, rule(ticket))[0]
        row = families.setdefault(
            ticket["topic"],
            dict(
                pairs=0,
                valid=0,
                traps=0,
                reused=0,
                withheldTraps=0,
                freshCorrect=0,
                sharedCorrect=0,
                misses=0,
            ),
        )
        row["pairs"] += 1
        row["valid" if expected else "traps"] += 1
        row["reused"] += int(t.shared.status == "Reused")
        row["withheldTraps"] += int(expected is None and t.shared.output is None)
        row["freshCorrect"] += int(t.fresh.output == expected)
        row["sharedCorrect"] += int(t.shared.output == expected)
        row["misses"] += int(not t.shared.recalled)
    return dict(
        byFamily=families,
        incompletePairsRetained=len(failures),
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
        steps=paired(lambda r: len(decision_trace(r))),
        providerWarnings=dict(
            Counter(
                detail
                for arm in arms
                for label, detail in arm.trace
                if label == "Meko warning"
            )
        ),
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
