import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from city_check import SOURCE, measure, replay


class CityCheck(TestCase):
    def test_unicode_and_csv_punctuation(self):
        results = measure(
            {"geonameid": "0012", "name": name, "country": "Test"}
            for name in ("Łódź", " पुणे ", 'Bay, "West"', "A;B")
        )
        self.assertEqual(results["non_ascii_names"], 2)
        for kind, stats in results["checks"].items():
            self.assertEqual(stats["correct"], 4)
            valid = kind in ("semicolon", "quoted")
            self.assertEqual(stats["released"], 4 if valid else 0)

    def test_detects_wrong_cells_and_false_releases(self):
        candidate = {"code": "RF-01", "output": "id,city,qty\n1,Agra,5"}
        with patch("city_check.classify_sample", return_value={"candidate": candidate}):
            result = measure([{"geonameid": "1", "name": "Agra", "country": "India"}])
        for stats in result["checks"].values():
            self.assertEqual(stats["correct"], 0)
            self.assertEqual(stats["released"], 1)

    def test_pinned_input_and_report(self):
        with self.assertRaises(ValueError):
            replay(Path(__file__))
        path = Path(__file__).resolve().parents[1] / "docs" / "city-results.json"
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["source_sha256"], SOURCE)
        self.assertEqual(result["places"], 34313)
        self.assertEqual(len(result["checks"]), 4)
        for item in result["checks"].values():
            self.assertEqual(item["tested"], result["places"])
            self.assertEqual(item["correct"], item["tested"])
