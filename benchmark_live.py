"""Plan or run bounded comparisons against an owner-operated local RelayFix server."""

import argparse
import json
import os

import httpx

from engine import TICKETS
from score_pairs import summarize

SOURCES = tuple(range(101, 149, 6))


def plan(state):
    if not state.get("live"):
        raise ValueError("Start an isolated live workspace first.")
    rows = state.get("trials", [])
    failed = state.get("failedComparisons", [])
    if failed:
        raise ValueError(
            "Review and export failed comparisons before continuing manually."
        )
    if rows:
        summarize({"mode": "live", "trials": rows})
    done = {(t["ticket"], t["originRun"]) for t in rows}
    remaining = []
    for offsets in ((1, 3, 4), (2, 5)):
        for source in SOURCES:
            entry = state["bank"].get(TICKETS[source]["topic"])
            if not entry or entry["source"] != source or not entry.get("originRun"):
                raise ValueError(
                    f"Review and publish source #{source} in the UI first."
                )
            for offset in offsets:
                pair = (source + offset, entry["originRun"])
                if pair not in done:
                    remaining.append(pair)
    if len(rows) + len(remaining) != 40:
        raise ValueError(
            "Unexpected or duplicate comparisons. Use a dedicated benchmark workspace."
        )
    return remaining


def run(client, limit, key):
    def read():
        return client.get("/api/state").raise_for_status().json()

    state = read()
    tasks = plan(state)
    print(
        f"{len(tasks)} pairs remaining. This invocation can make up to {4 * min(limit, len(tasks))} model calls."
    )
    if limit and not key:
        raise ValueError("Set REVIEW_KEY in the local shell.")
    for ticket, _origin in tasks[:limit]:
        response = client.post(
            f"/api/compare/{ticket}",
            params={"rev": state["rev"]},
            headers={"X-Relay": "1", "X-Review-Key": key},
        )
        response.raise_for_status()
        state = read()
        if plan(state) != tasks[1:]:
            raise ValueError(
                "Unexpected change. Inspect the workspace and export before continuing."
            )
        tasks = tasks[1:]
        print(f"#{ticket} completed. {len(tasks)} remaining.", flush=True)
    if state.get("trials"):
        print(
            json.dumps(summarize({"mode": "live", "trials": state["trials"]}), indent=2)
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-pairs",
        type=int,
        choices=range(1, 41),
        metavar="1..40",
        help="Explicitly run up to this many pairs. Can incur model fees and writes Meko conversations.",
    )
    args = parser.parse_args()
    with httpx.Client(
        base_url="http://127.0.0.1:8000",
        timeout=120,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        try:
            run(client, args.run_pairs or 0, os.getenv("REVIEW_KEY"))
        except (ValueError, httpx.HTTPError) as exc:
            raise SystemExit(
                f"Stopped. {exc} Inspect Performance before any retry."
            ) from None
