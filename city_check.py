"""Replay public place names through the unlabelled verifier, without network calls."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from engine import classify_sample

SOURCE = "c6bcb156ee41f8a3b513edc041b6a11b7a57e38bc318ab6f70dbcb23db7df914"


def cases(row):
    ident, name = row["geonameid"], row["name"]
    address = name + ", " + row["country"]
    buf = io.StringIO()
    csv.writer(buf, delimiter=";").writerow([ident, name, "05"])
    yield "semicolon", "id;city;qty\r\n" + buf.getvalue(), "RF-01", [ident, name, "05"]
    prefix = "id,city,qty\n" + ident + ',"' + address.replace('"', '""')
    yield "quoted", prefix + '",05', "RF-02", [ident, address, "05"]
    yield "missing_quantity", prefix + '",', None, None
    yield "unclosed_quote", prefix + ",05", None, None


def measure(rows):
    results = {}
    total = non_ascii = 0
    for row in rows:
        total += 1
        non_ascii += not row["name"].isascii()
        for kind, raw, code, expected in cases(row):
            stats = results.setdefault(kind, {"tested": 0, "correct": 0, "released": 0})
            stats["tested"] += 1
            if not 0 < len(raw) <= 1024:
                raise ValueError("Input outside the sample endpoint size limit")
            candidate = classify_sample(raw)["candidate"]
            if candidate is None:
                stats["correct"] += expected is None
                continue
            stats["released"] += 1
            cells = list(csv.reader(io.StringIO(candidate["output"]), strict=True))
            stats["correct"] += candidate["code"] == code and cells == [
                ["id", "city", "qty"],
                expected,
            ]
    if not total:
        raise ValueError("No city records")
    return {"places": total, "non_ascii_names": non_ascii, "checks": results}


def replay(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE:
        raise ValueError("Use the pinned world-cities.csv in docs/CITY-CHECK.md")
    return {
        "source_sha256": SOURCE,
        **measure(csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    report = replay(args.source)
    print(json.dumps(report, indent=2))
    if args.verify:
        saved = Path(__file__).parent / "docs" / "city-results.json"
        if report != json.loads(saved.read_text(encoding="utf-8")):
            raise SystemExit("Results changed from the recorded replay")
    if any(v["tested"] != v["correct"] for v in report["checks"].values()):
        raise SystemExit("Unexpected repairs or withheld rows")
