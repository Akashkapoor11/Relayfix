import hashlib
import json
from pathlib import Path
from unittest import TestCase


class HistoricalReport(TestCase):
    def test_pilot_payload_matches_recorded_artifact(self):
        record = json.loads(Path("docs/live-report.json").read_text(encoding="utf-8"))
        payload = json.dumps(
            record["report"], sort_keys=True, indent=2, allow_nan=False
        ).encode()
        digest = hashlib.sha256(payload).hexdigest()
        self.assertEqual(digest, record["artifact"]["content_hash"])
        self.assertEqual(record["artifact"]["filename"], f"relayfix-{digest[:12]}.json")
        for run in record["guided_live_runs"].values():
            if "conversation" in run:
                self.assertRegex(run["conversation"], r"^[0-9a-f]{32}$")
