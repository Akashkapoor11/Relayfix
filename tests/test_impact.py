"""Offline checks for pilot arithmetic and synthetic, unlabelled CSV samples."""

import csv
import json
from decimal import Decimal
from pathlib import Path
from statistics import median
from unittest import TestCase

from engine import classify_sample


class PilotEvidence(TestCase):
    def test_transcribed_pairs(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        with (docs / "pilot-pairs.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        metrics = json.loads((docs / "live-report.json").read_text(encoding="utf-8"))[
            "report"
        ]["metrics"]
        self.assertEqual(len(rows), metrics["completedPairs"])
        self.assertEqual({r["ticket"] for r in rows}, {"102", "103", "107"})
        for row in rows:
            self.assertTrue(
                (docs / "evidence" / f"compare-{row['ticket']}.jpg").is_file()
            )
            self.assertEqual(
                row["outcome"],
                "both_withheld" if row["ticket"] == "103" else "matching_csv",
            )
        resolved = [r for r in rows if r["outcome"] == "matching_csv"]
        self.assertEqual(len(resolved), metrics["identicalNonemptyOutputs"])
        self.assertEqual(len(rows) - len(resolved), metrics["bothWithheld"])
        for col, key, expected in [
            ("tokens", "tokens", (2612, 1606)),
            ("ms", "milliseconds", (Decimal("90001.57"), Decimal("42681.89"))),
            ("steps", "steps", (12, 10)),
            ("calls", "modelCalls", (4, 2)),
        ]:
            savings = []
            for idx, arm in enumerate(("fresh", "shared")):
                field = f"{arm}_{col}"
                values = [Decimal(r[field]) for r in rows]
                self.assertEqual(float(median(values)), metrics[key][arm + "Median"])
                self.assertEqual(
                    sum(Decimal(r[field]) for r in resolved), expected[idx]
                )
                savings.append(values)
            paired = [a - b for a, b in zip(*savings, strict=True)]
            self.assertAlmostEqual(
                float(median(paired)), metrics[key]["medianPairedSaving"]
            )


class UnlabelledImports(TestCase):
    def test_exact_repairs(self):
        # Only raw CSV and an optional schema instruction reach the classifier.
        for code, raw, expected, pad in [
            (
                "RF-01",
                "id;city;qty\r\n007;São Paulo;03\r\n",
                "id,city,qty\n007,São Paulo,03",
                False,
            ),
            (
                "RF-02",
                'id,city,qty\n87,"York, ""West""",04',
                'id,city,qty\n87,"York, ""West""",04',
                False,
            ),
            ("RF-03", "id,date\n15,29/02/2024", "id,date\n15,2024-02-29", False),
            ("RF-04", "id;amount\n91;0,05", "id,amount\n91,0.05", False),
            ("RF-05", "\ufeffid,city,qty\n8,Łódź,00", "id,city,qty\n8,Łódź,00", False),
            (
                "RF-06",
                "customer_id,city,qty\n004,पुणे,20",
                "id,city,qty\n004,पुणे,20",
                False,
            ),
            (
                "RF-07",
                "id,city,qty\r\n\r\n11,台北,02",
                "id,city,qty\n11,台北,02",
                False,
            ),
            ("RF-08", "id,city,qty\n42,Accra,09", "id,city,qty\n000042,Accra,09", True),
        ]:
            with self.subTest(code=code):
                result = classify_sample(raw, six_digit_ids=pad)
                self.assertEqual(result["matches"], 1)
                self.assertEqual(result["candidate"]["code"], code)
                self.assertEqual(result["candidate"]["output"], expected)

    def test_width_is_required_after_other_repairs(self):
        for raw in ("id;city;qty\n12;Rome;02", 'id,city,qty\n1234567,"Rome, IT",04'):
            with self.subTest(raw=raw):
                self.assertIsNotNone(classify_sample(raw)["candidate"])
                strict = classify_sample(raw, six_digit_ids=True)
                self.assertEqual(strict["matches"], 0)
                self.assertIsNone(strict["candidate"])
        valid = classify_sample("id;city;qty\n000012;Rome;02", six_digit_ids=True)
        self.assertEqual(valid["candidate"]["output"], "id,city,qty\n000012,Rome,02")

    def test_withhold_uncertain_inputs(self):
        for raw, pad, matches in [
            ("id,date\n15,29/02/2025", False, 0),
            ("id,date\n15,05/06/2026", False, 0),
            ("id;amount\n91;0,005", False, 0),
            ("id;city;qty\n07;Lima;02\n08;Oslo;01", False, 0),
            ("id,city,qty\n42,Accra,09", False, 0),
            ("id,city,qty\n1234567,Accra,09", True, 0),
            ('id,city,qty\n42,"Accra, GH",09', True, 2),
            ('id,city,qty\n87,"York, West,04', False, 0),
        ]:
            with self.subTest(raw=raw):
                result = classify_sample(raw, six_digit_ids=pad)
                self.assertEqual(result["matches"], matches)
                self.assertIsNone(result["candidate"])
