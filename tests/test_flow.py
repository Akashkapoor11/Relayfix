import asyncio
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pg_fixture import isolated_database

import main
from engine import TICKETS, bench, investigate, rule, verify


class TestFlow(unittest.TestCase):
    def setUp(self):
        url = self.enterContext(isolated_database())
        self.enterContext(
            patch.dict(os.environ, {"DATABASE_URL": url, "RELAY_MODE": "sandbox"})
        )
        self.enterContext(patch.object(main, "LIVE", False))
        self.c = self.enterContext(TestClient(main.app))
        self.assertEqual(self.c.get("/health").status_code, 200)
        self.state()

    def state(self):
        return self.c.get("/api/state").json()

    def post(self, op, k, code=200, rev=None):
        if rev is None:
            rev = self.state()["rev"]
        res = self.c.post(f"/api/{op}/{k}?rev={rev}", headers={"X-Relay": "1"})
        self.assertEqual(res.status_code, code, res.text)
        return self.state()

    def test_correction_and_publish_check_current_version(self):
        with (
            patch.object(main, "LIVE", True),
            patch.dict(
                os.environ,
                {
                    "REVIEW_KEY": "test",
                    "MEKO_DATAPACK_ID": "fixture",
                    "AMP_DATABASE_URL": "mock",
                },
            ),
            patch(
                "cloud.run",
                return_value=dict(
                    investigate(TICKETS[103], None),
                    messageId="old",
                    conversation="original",
                ),
            ),
            patch(
                "cloud.compatible_version",
                side_effect=[False, TimeoutError(), True, False],
            ) as gate,
            patch("cloud.publish") as publish,
        ):
            self.c.headers["x-review-key"] = "test"
            self.post("run", 103)
            for code in (409, 502):
                self.assertEqual(
                    self.post("resolve", 103, code)["runs"]["103"]["status"],
                    "Escalated",
                )
            correction = self.post("resolve", 103)["runs"]["103"]
            self.assertNotIn("messageId", correction)
            self.assertNotIn("conversation", correction)
            self.assertTrue(correction["parentRun"])
            self.assertEqual(self.state()["decisions"][1]["messageId"], "old")
            trace = correction["trace"]
            self.assertIn(["AMP version check", "RF-02 supported for v2"], trace)
            self.assertFalse(self.post("publish", 103, 409).get("pending"))
            gate.assert_awaited_with("RF-02", "v2")
            publish.assert_not_awaited()

    def test_failed_pair_retained_without_partial_score(self):
        with (
            patch.object(main, "LIVE", True),
            patch.dict(
                os.environ,
                {
                    "REVIEW_KEY": "test",
                    "MEKO_DATAPACK_ID": "fixture",
                    "AMP_DATABASE_URL": "",
                },
            ),
            patch("cloud.run", return_value=investigate(TICKETS[101], None)),
            patch("cloud.publish", return_value="m"),
        ):
            self.c.headers["x-review-key"] = "test"
            self.post("run", 101)
            self.post("publish", 101)
            with (
                patch("main.compare_live", side_effect=RuntimeError("private detail")),
                self.assertLogs(level="ERROR") as logs,
            ):
                state = self.post("compare", 102, 502)
            self.assertNotIn("private detail", str(logs.output))
            self.assertEqual(state["failedComparisons"][0]["ticket"], 102)
            self.assertFalse(state.get("trials"))

    def test_unlabelled_samples_are_ephemeral(self):
        before = self.state()

        def check(body, code=200):
            r = self.c.post("/api/sample", json=body, headers={"X-Relay": "1"})
            self.assertEqual(r.status_code, code)
            return r.json()

        with patch("cloud.run") as remote:
            ok = check({"raw": "id;city;qty\n9067;Agra;03"})
            self.assertEqual(ok["candidate"]["output"], "id,city,qty\n9067,Agra,03")
            self.assertEqual(ok["checked"], 8)
            clean = "id,city,qty\n101,Pune,09"
            self.assertIsNone(check({"raw": clean})["candidate"])
            self.assertIn(
                "000101",
                check({"raw": clean, "sixDigitIds": True})["candidate"]["output"],
            )
            ambiguous = check(
                {"raw": 'id,city,qty\n42,"Agra, IN",08', "sixDigitIds": True}
            )
            self.assertGreater(ambiguous["matches"], 1)
            self.assertIsNone(ambiguous["candidate"])
            self.assertIsNone(check({"raw": "broken"})["candidate"])
            check({"raw": "x" * 1025}, 422)
            check({"raw": "x", "topic": "Column count"}, 422)
            remote.assert_not_called()
        self.assertEqual(self.state(), before)

    def test_full_benchmark_fits_one_export(self):
        for source in range(101, 149, 6):
            self.post("run", source)
            self.post("publish", source)
            for offset in (1, 3, 4, 2, 5):
                self.post("compare", source + offset)
        records = self.state()["trials"]
        self.assertEqual(len(records), 40)
        self.assertEqual(len({t["ticket"] for t in records}), 40)
        self.assertEqual(len({t["originRun"] for t in records}), 8)
        self.assertEqual(sum(t["shared"]["status"] == "Reused" for t in records), 24)
        self.assertEqual(sum(t["shared"]["status"] == "Escalated" for t in records), 16)
        self.assertTrue(
            all(t["shared"]["output"] == t["fresh"]["output"] for t in records)
        )

    def test_story(self):
        self.post("run", 101)
        self.post("publish", 101)
        self.assertEqual(self.post("run", 102)["runs"]["102"]["status"], "Reused")
        self.assertEqual(self.post("run", 103)["runs"]["103"]["status"], "Escalated")
        self.post("publish", 103, 409)
        self.post("retire", 101)
        self.assertFalse(self.post("run", 102)["runs"]["102"]["recalled"])
        self.assertFalse(self.post("reset", 101)["runs"])

    def test_isolated(self):
        self.post("run", 101)
        self.post("run", 102, 409, 0)
        self.c.cookies.clear()
        self.assertFalse(self.state()["runs"])

    def test_invalid(self):
        self.assertEqual(self.c.post("/api/run/101?rev=0").status_code, 403)
        self.post("publish", 102, 409)
        self.post("run", 999, 404)

    def test_remote_protected(self):
        with (
            patch.object(main, "LIVE", True),
            patch.dict(
                os.environ, {"REVIEW_KEY": "private", "MEKO_DATAPACK_ID": "test"}
            ),
        ):
            self.assertEqual(
                self.c.post("/api/run/101?rev=0", headers={"X-Relay": "1"}).status_code,
                403,
            )

    def test_fixtures(self):
        for k, t in TICKETS.items():
            expected = (k - 101) % 6 not in (2, 5)
            raw = t["raw"]
            self.assertEqual(bool(verify(t, rule(t))[0]), expected, k)
            self.assertEqual(t["raw"], raw)
            self.assertFalse(verify(t, dict(rule(t), version="v0"))[0])
        self.assertEqual(
            verify(TICKETS[102], rule(TICKETS[101]))[0], "id,city,qty\n102,Kanpur,09"
        )

    def test_bench(self):
        a = bench()
        self.assertEqual(len(a), 96)
        self.assertEqual(sum(x["outcome"] == "Reused" for x in a), 24)
        self.assertEqual(sum(x["outcome"] == "Escalated" for x in a), 32)

    def test_human_escalation(self):
        self.post("run", 101)
        self.post("publish", 101)
        self.post("run", 103)
        correction = self.post("resolve", 103)
        self.assertIn('"Delhi, IN"', correction["runs"]["103"]["output"])
        self.assertNotIn("Quoted fields", correction["bank"])
        self.post("publish", 103)
        state = self.post("run", 107)
        self.assertEqual(state["runs"]["107"]["status"], "Reused")
        self.assertEqual(
            state["runs"]["107"]["rule"]["originRun"], state["runs"]["103"]["runId"]
        )
        self.post("run", 103, 409)
        self.post("retire", 103)
        self.assertEqual(self.post("run", 107)["runs"]["107"]["status"], "Verified")

    def test_guest_never_triggers_cloud(self):
        with (
            patch.object(main, "LIVE", True),
            patch.dict(
                os.environ, {"REVIEW_KEY": "mock-only", "MEKO_DATAPACK_ID": "demo"}
            ),
            patch("cloud.run") as cloud,
        ):
            self.c.headers["x-relay-mode"] = "sandbox"
            self.assertFalse(self.post("run", 101)["live"])
            self.assertEqual(cloud.call_count, 0)
            del self.c.headers["x-relay-mode"]
            self.assertEqual(self.state()["runs"], {})
            self.post("run", 101, 403)

    def test_api_guards_and_request_ids(self):
        res = self.c.get("/api/state")
        self.assertEqual(res.headers["cache-control"], "no-store")
        self.assertIn("app;dur=", res.headers["server-timing"])
        self.assertNotEqual(
            res.headers["x-request-id"], self.c.get("/health").headers["x-request-id"]
        )
        self.post("bad-action", 101, 422)
        self.post("run", 101, 422, -1)

    def test_delayed_index_no_duplicate_publish(self):
        import uuid

        from engine import investigate

        with (
            patch.object(main, "LIVE", True),
            patch.dict(
                os.environ,
                {"REVIEW_KEY": "test", "MEKO_DATAPACK_ID": str(uuid.uuid4())},
            ),
            patch("cloud.run", return_value=investigate(TICKETS[101], None)),
            patch("cloud.publish", side_effect=TimeoutError) as publish,
            patch("cloud.check_publication", side_effect=[False, True, True]) as check,
            patch.dict(os.environ, {"AMP_DATABASE_URL": "mock"}),
            patch("cloud.compatible_version", side_effect=[True, False, True]),
        ):
            self.c.headers["x-review-key"] = "test"
            self.post("run", 101)
            state = self.post("publish", 101, 502)
            self.assertEqual(
                state["pending"]["Column count"], state["runs"]["101"]["runId"]
            )
            self.post("run", 101, 409)
            self.post("publish", 101, 409)
            self.assertFalse(self.post("reconcile", 101, 409)["bank"])
            denied = self.post("reconcile", 101, 409)
            self.assertTrue(denied["pending"])
            self.assertFalse(denied["bank"])
            accepted = self.post("reconcile", 101)
            self.assertEqual(accepted["bank"]["Column count"]["source"], 101)
            self.assertFalse(accepted["pending"])
            self.post("reconcile", 101, 409)
            publish.assert_awaited_once()
            self.assertEqual(check.await_count, 3)

    def test_address_preservation(self):
        with patch.dict(TICKETS[103], raw='id,city,qty\n103,"Portland, OR",08'):
            self.post("run", 103)
            corrected = self.post("resolve", 103)["runs"]["103"]
            self.assertEqual(corrected["output"], TICKETS[103]["raw"])

    def test_invalid_mode(self):
        with (
            patch.dict(os.environ, {"RELAY_MODE": "lve"}),
            self.assertRaisesRegex(RuntimeError, "RELAY_MODE"),
            TestClient(main.app),
        ):
            pass

    def test_same_ticket_control(self):
        self.post("compare", 102, 409)
        self.post("run", 101)
        initial = self.post("publish", 101)
        self.post("compare", 101, 409)
        state = self.post("compare", 102)
        trial = state["trials"][0]
        self.assertFalse(trial["fresh"]["recalled"])
        self.assertTrue(trial["shared"]["recalled"])
        self.assertEqual(trial["fresh"]["output"], trial["shared"]["output"])
        for field in ("bank", "runs", "decisions"):
            self.assertEqual(state[field], initial[field])
        rejected = self.post("compare", 103)["trials"][0]
        self.assertEqual(rejected["shared"]["status"], "Escalated")
        self.assertIsNone(rejected["shared"]["output"])
        self.post("retire", 101)
        self.post("compare", 102, 409)
        self.assertFalse(self.post("reset", 101).get("trials"))


class ComparisonFailure(unittest.IsolatedAsyncioTestCase):
    async def test_failure_stops_sibling(self):
        for failed_control in (False, True):
            await self.check_direction(failed_control)

    async def check_direction(self, failed_control):
        started = asyncio.Event()
        stopped = asyncio.Event()

        async def run(ticket, approved, control=False):
            if control == failed_control:
                await started.wait()
                raise RuntimeError("sensitive upstream detail")
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        with patch("cloud.run", run), self.assertRaises(ExceptionGroup) as failure:
            await asyncio.wait_for(
                main.compare_live(TICKETS[102], rule(TICKETS[101])), 2
            )
        self.assertTrue(stopped.is_set())
        self.assertEqual(main.root_error(failure.exception), "RuntimeError")


class PublicationTests(unittest.TestCase):
    def test_retired_live_approval_requires_new_run(self):
        from contextlib import asynccontextmanager

        import cloud
        from engine import content

        with (
            isolated_database() as url,
            patch.dict(
                os.environ,
                {
                    "DATABASE_URL": url,
                    "RELAY_MODE": "live",
                    "REVIEW_KEY": "test",
                    "MEKO_DATAPACK_ID": "test",
                    "AMP_DATABASE_URL": "",
                    "MEKO_API_KEY": "mock",
                    "OPENAI_API_KEY": "mock",
                    "OPENAI_MODEL": "mock",
                },
            ),
            patch.object(main, "LIVE", True),
            TestClient(main.app) as c,
            patch("cloud.run", side_effect=lambda *_: investigate(TICKETS[101], None)),
            patch("cloud.publish", side_effect=["first", TimeoutError()]) as publish,
        ):
            c.headers.update({"X-Relay": "1", "X-Review-Key": "test"})

            def post(action, status=200):
                rev = c.get("/api/state").json()["rev"]
                self.assertEqual(
                    c.post(f"/api/{action}/101?rev={rev}").status_code, status
                )
                return c.get("/api/state").json()

            post("run")
            old = post("publish")["bank"]["Column count"]
            post("retire")
            post("publish", 409)
            current = post("run")["runs"]["101"]
            self.assertNotEqual(current["rule"]["approvalId"], old["approvalId"])
            self.assertNotEqual(current["runId"], old["originRun"])
            post("publish", 502)
            hits = [content(old)]

            @asynccontextmanager
            async def client():
                async def call(name, **kwargs):
                    return (
                        {"conversation_id": "c"}
                        if name == "conversation_create"
                        else {"results": hits}
                    )

                yield call

            with patch.object(cloud, "client", client):
                self.assertFalse(post("reconcile", 409)["bank"])
                hits.append(content(current["rule"]))
                self.assertEqual(
                    post("reconcile")["bank"]["Column count"]["originRun"],
                    current["runId"],
                )
            self.assertEqual(publish.await_count, 2)
