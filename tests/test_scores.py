import unittest

from engine import TICKETS, content, investigate, rule
from meko_evidence import report
from score_pairs import summarize


class Scores(unittest.TestCase):
    def test_unknowns_and_differences(self):
        item = TICKETS[102]
        memory = rule(TICKETS[101])

        def arm(hit):
            row = investigate(item, hit)
            return dict(
                row,
                runId=str(bool(hit)),
                model="example",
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
