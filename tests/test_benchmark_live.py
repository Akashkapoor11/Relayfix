from unittest import TestCase

import httpx

from benchmark_live import SOURCES, plan, run
from engine import TICKETS


class BenchmarkPlan(TestCase):
    def setUp(self):
        self.state = {
            "live": True,
            "rev": 4,
            "bank": {
                TICKETS[n]["topic"]: {"source": n, "originRun": str(n)} for n in SOURCES
            },
        }

    def test_matrix_and_guards(self):
        tasks = plan(self.state)
        self.assertEqual(len(set(tasks)), 40)
        self.assertEqual(tasks[:3], [(102, "101"), (104, "101"), (105, "101")])
        self.assertEqual(tasks[24], (103, "101"))
        for change in (dict(live=False), dict(bank={}), dict(failedComparisons=[{}])):
            with self.assertRaises(ValueError):
                plan(dict(self.state, **change))

    def test_dry_run_and_stop_on_first_failure(self):
        posts = []

        def handler(request):
            if request.method == "GET":
                self.assertNotIn("x-review-key", request.headers)
                return httpx.Response(200, json=self.state)
            posts.append(request.url.path)
            self.assertEqual(request.headers["x-review-key"], "fixture")
            return httpx.Response(502)

        with httpx.Client(
            transport=httpx.MockTransport(handler), base_url="http://127.0.0.1:8000"
        ) as c:
            run(c, 0, None)
            self.assertFalse(posts)
            with self.assertRaises(httpx.HTTPStatusError):
                run(c, 40, "fixture")
            self.assertEqual(posts, ["/api/compare/102"])

    def test_resume_all_families_with_simulated_responses(self):
        from unittest.mock import patch

        from engine import content, investigate, rule

        rows = []

        def handler(request):
            if request.method == "GET":
                return httpx.Response(200, json=dict(self.state, trials=rows))
            self.assertEqual(int(request.url.params["rev"]), self.state["rev"])
            self.state["rev"] += 1
            tid = int(request.url.path.split("/")[-1])
            source = 101 + 6 * ((tid - 101) // 6)
            memory = dict(rule(TICKETS[source]), originRun=str(source))

            def arm(hit):
                result = investigate(TICKETS[tid], hit)
                return dict(
                    result,
                    preview=content(result["rule"]),
                    runId=f"{tid}-{bool(hit)}",
                    model="simulated",
                    provider="mock",
                    modelCalls=1 if hit else 2,
                )

            rows.append(
                dict(
                    ticket=tid,
                    originRun=str(source),
                    at=1,
                    fresh=arm(None),
                    shared=arm(memory),
                )
            )
            return httpx.Response(200, json={"rev": self.state["rev"]})

        with (
            httpx.Client(
                transport=httpx.MockTransport(handler), base_url="http://127.0.0.1:8000"
            ) as client,
            patch("builtins.print"),
        ):
            run(client, 1, "fixture")
            run(client, 23, "fixture")
            self.assertEqual(len(rows), 24)
            run(client, 16, "fixture")
            run(client, 1, "fixture")
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({t["ticket"] for t in rows}), 40)
