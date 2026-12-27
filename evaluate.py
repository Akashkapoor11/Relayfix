"""Reproducible synthetic replay checks, separate from the 48-ticket inbox."""

import json
from collections import Counter
from pathlib import Path

from engine import TICKETS, investigate, rule


def cases():
    for i in range(300):
        f = i % 8
        n = i // 8
        source = TICKETS[101 + 6 * f]
        city = ["Delhi", "Québec", "東京", "München", "कानपुर"][n % 5]
        ident = str(2000 + i)
        head = "id,city,qty\n"
        row = f"{ident},{city},07"
        clean = head + row
        day = 13 + n % 15
        amount = f"{ident},{n:02d}"
        raw, expected, trap = [
            (clean.replace(",", ";"), clean, clean),
            (
                head + f'{ident},"{city}, West",07',
                head + f'{ident},"{city}, West",07',
                head + f'{ident},"{city}, West,07',
            ),
            (
                f"id,date\n{ident},{day}/02/2026",
                f"id,date\n{ident},2026-02-{day}",
                f"id,date\n{ident},04/02/2026",
            ),
            (
                f"id;amount\n{ident};{amount}",
                f"id,amount\n{ident}," + amount.replace(",", "."),
                f"id;amount\n{ident};{amount}9",
            ),
            ("\ufeff" + clean, clean, clean),
            ("customer_" + clean, clean, clean),
            (head + "\n" + row, clean, clean),
            (clean, head + "00" + row, head + "00" + row),
        ][f]
        category = ["valid", "near_match", "version_mismatch", "valid"][n % 4]
        ticket = dict(
            source,
            id=1000 + i,
            city=city,
            raw=trap if category == "near_match" else raw,
            version="v3" if category == "version_mismatch" else "v2",
        )
        yield ticket, rule(source), category, expected if category == "valid" else None


def evaluate():
    for ticket, memory, category, expected in cases():
        result = investigate(ticket, memory)
        ok = result["output"] == expected and result["status"] == (
            "Escalated" if expected is None else "Reused"
        )
        yield dict(
            case=ticket["id"],
            input=ticket["raw"],
            version=ticket["version"],
            rule=memory["code"],
            category=category,
            expected=expected,
            actual=result["output"],
            status=result["status"],
            passed=ok,
        )


if __name__ == "__main__":
    rows = list(evaluate())
    Path("docs/replay-results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(Counter((row["category"], row["passed"]) for row in rows))
    if not all(row["passed"] for row in rows):
        raise SystemExit(1)
