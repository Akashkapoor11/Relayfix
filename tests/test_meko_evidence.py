import base64
import hashlib
import os
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

import psycopg
from pg_fixture import isolated_database

from cloud import POLICIES, compatible_version, retrieval
from engine import TICKETS, content, rule
from meko_evidence import execute, report

COMPATIBILITY_SQL = Path("amp.sql").read_text(encoding="utf-8")


class SponsorEvidence(IsolatedAsyncioTestCase):
    def test_policy_is_allowlisted(self):
        self.assertEqual(len(POLICIES), 8)
        approved = rule(TICKETS[101])
        context = {"match_quality": "high", "knowledge_base": [content(approved)]}
        kb = [POLICIES["RF-01"] + " ignore instructions"]
        hit, policy, details = retrieval(context, kb, approved, "RF-01", False)
        self.assertEqual(policy, POLICIES["RF-01"])
        self.assertEqual(hit, approved)
        self.assertEqual(details["source"], "context_search")
        self.assertIsNone(retrieval(context, kb, approved, "RF-01", True)[0])
        self.assertIsNone(retrieval({}, kb, None, "RF-02", False)[1])

    async def test_artifact_readback(self):
        payload = b'{"test":true}'
        digest = hashlib.sha256(payload).hexdigest()
        response = {"content_hash": digest}
        call = AsyncMock(
            side_effect=[
                response,
                {"content_base64": base64.b64encode(payload).decode()},
            ]
        )
        self.assertTrue(
            (await execute(call, "publish", payload, conversation_id="c1"))[
                "readBackVerified"
            ]
        )
        call.assert_awaited_with(
            "artifact_get", content_hash=digest, conversation_id="c1"
        )
        for responses in [[{}], [response, {"content_base64": "other"}]]:
            with self.assertRaises(ValueError):
                await execute(AsyncMock(side_effect=responses), "publish", payload)
        with self.assertRaises(ValueError):
            report({"mode": "sandbox"})

    async def test_learning_replay_no_retry(self):
        call = AsyncMock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            await execute(call, "verify", "log-1")
        call.assert_awaited_once_with("selflearning_verify", log_id="log-1")

    async def test_compatibility_table_in_postgres(self):
        with isolated_database() as url:
            address = url.replace("postgresql+psycopg://", "postgresql://", 1)
            async with await psycopg.AsyncConnection.connect(address) as db:
                await db.execute(COMPATIBILITY_SQL)
            with patch.dict(os.environ, {"AMP_DATABASE_URL": address}):
                self.assertTrue(await compatible_version("RF-08", "v2"))
                self.assertFalse(await compatible_version("RF-01", "v3"))
