import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pg_fixture import isolated_database

import main
from engine import TICKETS, bench, rule, verify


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
            patch("cloud.check_publication", side_effect=[False, True]) as check,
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
            accepted = self.post("reconcile", 101)
            self.assertEqual(accepted["bank"]["Column count"]["source"], 101)
            self.assertFalse(accepted["pending"])
            self.post("reconcile", 101, 409)
            publish.assert_awaited_once()
            self.assertEqual(check.await_count, 2)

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
