import unittest

from engine import TICKETS, content, investigate, rule
from meko_evidence import report
from score_pairs import summarize


class Scores(unittest.TestCase):
    def test_unknowns_and_differences(self):
        item = TICKETS[102]
        memory = dict(rule(TICKETS[101]), originRun="source")

        def arm(hit):
            row = investigate(item, hit)
            return dict(
                row,
                modelCalls=1 if hit else 2,
                runId=str(bool(hit)),
                model="example",
                provider="mock",
                preview=content(row["rule"]),
                elapsedMs=10 if hit else 8,
                prompt_tokens=5 if hit else 15,
                completion_tokens=2,
            )

        data = dict(
            mode="live",
            trials=[
                dict(
                    ticket=102,
                    at=1,
                    originRun="source",
                    fresh=arm(None),
                    shared=arm(memory),
                )
            ],
        )
        preview = report(data)
        self.assertNotIn(b"Kanpur", preview)
        self.assertIn(b"completedPairs", preview)
        result = summarize(data, 1, 2)
        self.assertEqual(result["milliseconds"]["medianPairedSaving"], -2)
        self.assertEqual(result["tokens"]["pairs"], 0)
        self.assertEqual(result["identicalNonemptyOutputs"], 1)
        self.assertAlmostEqual(
            result["estimatedModelUSD"]["medianPairedSaving"], 0.00001
        )
        with self.assertRaises(ValueError):
            summarize(dict(data, mode="sandbox"))
        with self.assertRaises(ValueError):
            summarize(dict(data, trials=data["trials"] * 2))

        self.assertEqual(result["byFamily"]["Column count"]["reused"], 1)
        self.assertEqual(result["milliseconds"]["sharedP95"], 10)
        for bad in ("bad", [{}], None):
            with self.assertRaises(ValueError):
                summarize(dict(data, failedComparisons=bad))
        pair = data["trials"][0]
        notice = ("Meko warning", "memory_extraction_skipped")
        recorded = pair["shared"]["trace"]
        warned = dict(pair["shared"], trace=[*recorded, notice])
        exported = dict(data, trials=[dict(pair, shared=warned)])
        summary = summarize(exported)
        self.assertEqual(summary["steps"], result["steps"])
        self.assertEqual(summary["providerWarnings"], {notice[1]: 1})
        for change in (
            {"shared": dict(warned, trace=[notice])},
            {"shared": dict(warned, trace=[("Verified", "mismatch"), notice])},
            {"shared": dict(warned, trace=[*recorded, ("Meko warning", "other")])},
            {"ticket": 103},
            {"ticket": 999},
            {"at": 0},
            {"shared": dict(pair["shared"], trace=[("Escalated", "No fix")])},
            {
                "shared": dict(
                    pair["shared"], usage=0, prompt_tokens=500, completion_tokens=None
                )
            },
            {"shared": dict(pair["shared"], trace=[])},
            {"fresh": dict(pair["fresh"], modelCalls=0)},
            {"shared": dict(pair["shared"], elapsedMs=float("inf"))},
            {"shared": dict(pair["shared"], elapsedMs=-1)},
            {"shared": dict(pair["shared"], usage=True)},
            {"shared": dict(pair["shared"], rule=dict(memory, source=107))},
            {"originRun": "wrong"},
            {"shared": dict(pair["shared"], output="wrong")},
            {"fresh": dict(pair["fresh"], usage=-1)},
            {"shared": dict(pair["shared"], provider="other")},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                summarize(dict(data, trials=[dict(pair, **change)]))
        miss = dict(pair, shared=dict(arm(None), runId="miss"))
        self.assertEqual(summarize(dict(data, trials=[miss]))["recallMisses"], 1)

    def test_correction_and_withholding_are_scored_separately(self):
        def trial(tid, source, topic, human):
            ticket = TICKETS[tid]
            prior = dict(
                rule(dict(TICKETS[source], topic=topic)),
                human=human,
                originRun=f"source-{source}",
            )

            def arm(hit):
                result = investigate(ticket, hit)
                return dict(
                    result,
                    modelCalls=1 if hit else 2,
                    runId=f"{tid}-{bool(hit)}",
                    model="test",
                    provider="mock",
                    preview=content(result["rule"]),
                )

            return dict(
                ticket=tid,
                at=1,
                originRun=prior["originRun"],
                fresh=arm(None),
                shared=arm(prior),
            )

        data = dict(
            mode="live",
            trials=[
                trial(107, 103, "Quoted fields", True),
                trial(103, 101, "Column count", False),
            ],
        )
        metrics = summarize(data)
        self.assertEqual(metrics["bothWithheld"], 1)
        self.assertEqual(metrics["identicalNonemptyOutputs"], 1)
        self.assertEqual(metrics["recallMisses"], 0)
        fresh = data["trials"][0]["fresh"]
        original = fresh["runId"]
        fresh["runId"] = data["trials"][1]["originRun"]
        with self.assertRaisesRegex(ValueError, "published approvals"):
            summarize(data)
        fresh["runId"] = original
        data["trials"][0]["shared"]["rule"]["human"] = False
        with self.assertRaises(ValueError):
            summarize(data)
