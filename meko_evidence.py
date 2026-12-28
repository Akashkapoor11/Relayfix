"""Owner-operated Meko evidence tools. Only explicit publish and verify commands write."""

import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path

from cloud import POLICIES, client, ensure_conversation, ident, search_records
from score_pairs import summarize


def report(data):
    metrics = summarize(data)
    # Reconstruct an allowlisted report. No raw conversations or workspace credentials.
    if not isinstance(metrics["model"], str) or len(metrics["model"]) > 100:
        raise ValueError("Invalid model name")
    return json.dumps(
        {
            "project": "RelayFix",
            "theme": "Never Solve It Twice",
            "method": "Same input, both search Meko, control ignores approved fixes. Completed pairs only. Positive difference means lower use with recall.",
            "metrics": metrics,
        },
        sort_keys=True,
        indent=2,
        allow_nan=False,
    ).encode()


async def publish_report(call, payload, conversation_id=None):
    digest = hashlib.sha256(payload).hexdigest()
    encoded = base64.b64encode(payload).decode()
    scope = {"conversation_id": conversation_id} if conversation_id else {}
    saved = await call(
        "artifact_put",
        filename=f"relayfix-{digest[:12]}.json",
        content_base64=encoded,
        content_type="application/json",
        **scope,
    )
    remote = ident(saved, "content_hash")
    if remote != digest:
        raise ValueError("Unconfirmed hash. Inspect the datapack before retrying.")
    fetched = await call("artifact_get", content_hash=remote, **scope)
    if ident(fetched, "content_base64") != encoded:
        raise ValueError("Artifact read-back unverified. Inspect the datapack.")
    return {"content_hash": digest, "readBackVerified": True}


async def execute(call, action, value, conversation_id=None):
    scope = {"conversation_id": conversation_id} if conversation_id else {}
    if action == "check":
        hits = await call(
            "knowledgebase_search",
            query="Importer v2 support policy RF-01",
            **scope,
        )
        return {
            "playbookClausesFound": [
                k
                for k, v in POLICIES.items()
                if any(v in text for text, _ in search_records(hits))
            ]
        }
    if action == "learning":
        return await call("selflearning_status", **scope)
    if action == "weak":
        return await call("selflearning_query_log", band="low", **scope)
    if action == "verify":
        return await call("selflearning_verify", log_id=value, **scope)
    if action == "publish":
        return await publish_report(call, value, conversation_id=conversation_id)
    raise ValueError("Unknown action")


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for name in ("check", "learning", "weak"):
        subs.add_parser(name)
    verify = subs.add_parser("verify")
    verify.add_argument("log_id")
    verify.add_argument("--confirm", action="store_true", required=True)
    for name in ("preview", "publish"):
        command = subs.add_parser(name)
        command.add_argument("export", type=Path)
        if name == "publish":
            command.add_argument("--confirm-hash", required=True)
    args = parser.parse_args()
    value = getattr(args, "log_id", None)
    if args.action in ("preview", "publish"):
        value = report(json.loads(args.export.read_text(encoding="utf-8")))
        digest = hashlib.sha256(value).hexdigest()
        if args.action == "preview":
            print(value.decode())
            print("Review SHA-256", digest)
            return
        if args.confirm_hash != digest:
            parser.error("Report changed. Preview it again before sharing.")
    async with client() as call:
        cid = await ensure_conversation(
            call, f"RelayFix evidence {args.action}", agent="Reviewer"
        )
        result = await asyncio.wait_for(
            execute(call, args.action, value, conversation_id=cid), 60
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
