"""Synthetic support cases. Every transform is deterministic, bounded and read-only."""

import csv
import datetime
import io
import re
import time

RULES = [
    (
        "Column count",
        "Use a semicolon delimiter",
        "The importer puts every field in the first column.",
        "Wrong number of fields",
    ),
    (
        "Quoted fields",
        "Respect double-quoted cells",
        "Addresses containing commas are split across columns.",
        "An address breaks my import",
    ),
    (
        "Date format",
        "Convert day-first dates to ISO",
        "The order date is rejected by our importer.",
        "Invalid order date",
    ),
    (
        "Decimal separator",
        "Normalize decimal commas",
        "The amount column fails validation.",
        "Price format rejected",
    ),
    (
        "Encoding",
        "Remove the UTF-8 signature",
        "Our first header contains a strange character.",
        "First header not recognized",
    ),
    (
        "Header alias",
        "Map customer_id to id",
        "The importer cannot find the customer identifier.",
        "Missing id column",
    ),
    (
        "Empty rows",
        "Skip completely empty rows",
        "An empty line stopped my batch.",
        "Blank record in the middle",
    ),
    (
        "Identifier width",
        "Restore six-digit numeric IDs",
        "Leading zeros disappeared from my customer IDs.",
        "Identifier is too short",
    ),
]
TICKETS = {}
# First three IDs form the guided demo.
for f, (topic, _fix, msg, title) in enumerate(RULES):
    for j in range(6):
        k = 101 + 6 * f + [0, 1, 3, 4, 2, 5][j]
        bad = j >= 4
        city = ["Pune", "Kanpur", "Lucknow", "Jaipur", "Delhi", "Mumbai"][j]
        row = f"{k},{city},09"
        head = "id,city,qty"
        if f == 0:
            data = (
                (head + "\n" + row).replace(",", ";")
                if not bad
                else head + f'\n{k},"{city}, IN",08'
            )
        elif f == 1:
            data = head + f'\n{k},"{city}, IN' + ("" if bad else '"') + ",05"
        elif f == 2:
            data = f"id,date\n{k},{5 if bad else 15 + j:02}/04/2026"
        elif f == 3:
            data = f"id;amount\n{k};12," + ("341" if bad else f"0{j}")
        elif f == 4:
            data = ("�" if bad else "\ufeff") + head + "\n" + row
        elif f == 5:
            data = (
                ("user,id,city,qty" if bad else "customer_id,city,qty")
                + "\n"
                + ("X," if bad else "")
                + row
            )
        elif f == 6:
            data = head + "\n" + (",,07" if bad else "") + "\n" + row
        else:
            data = head + f"\n{'X' if bad else ''}{k},{city},09"
        text = [
            msg,
            "Same issue in a new export. " + msg,
            "Please check this batch. " + title + ".",
            "Import ruk gaya. " + title + ".",
            "This looks like an earlier issue. " + title + ".",
            "Can you check this file? " + title + ".",
        ][j]
        TICKETS[k] = dict(
            id=k,
            topic=topic,
            title=title if k != 102 else "Entire row in cell A",
            body=text,
            raw=data,
            city=city,
            version="v2",
            agent=["Atlas", "Nova", "Lumen", "Nova", "Lumen", "Atlas"][j],
        )


def key(t):
    return next(i for i, r in enumerate(RULES) if r[0] == t["topic"])


def rule(t):
    return dict(
        code=f"RF-{key(t) + 1:02}",
        op=key(t),
        source=t["id"],
        fix=RULES[key(t)][1],
        topic=t["topic"],
        version=t["version"],
    )


def content(r):
    marker = f" Approval {r['approvalId']}." if r.get("approvalId") else ""
    return f"RelayFix {r['code']} ticket {r['source']} / {r['topic']} / {r['version']} / {r['fix']}. Test on a copy. Escalate on failed checks.{marker}"


def verify(t, r):
    f = r["op"]
    data = t["raw"]
    if t["version"] != r["version"] or key(t) != f:
        return None, "Incompatible schema or product version."
    try:
        if f == 4:
            if not data.startswith("\ufeff"):
                return None, "No UTF-8 signature detected."
            data = data.removeprefix("\ufeff")
        rows = list(
            csv.reader(
                io.StringIO(data), delimiter=";" if f in (0, 3) else ",", strict=True
            )
        )
        if f == 6:
            if [] not in rows:
                return None, "No empty record found."
            rows = [x for x in rows if x]
        if len(rows) != 2:
            return (
                None,
                "Expected one complete data row. A partial row cannot be dropped.",
            )
        h, a = rows
        if f == 5:
            if not h or h[0] != "customer_id":
                return None, "No customer_id alias found."
            h[0] = "id"
        expected = {2: ["id", "date"], 3: ["id", "amount"]}.get(
            f, ["id", "city", "qty"]
        )
        if h != expected or len(a) != len(expected):
            return (
                None,
                f"Expected {len(expected)} fields with the approved headers. Found {len(h)} header fields and {len(a)} values.",
            )
        if not all(cell.strip() for cell in a):
            return None, "Required cells are missing."
        if not re.fullmatch(r"[0-9]+", a[0]):
            return None, "A numeric customer ID is required."
        if len(a) == 3 and not re.fullmatch(r"[0-9]+", a[2]):
            return None, "A numeric quantity is required."
        if f == 1 and "," not in a[1]:
            return None, "No quoted delimiter found in the city cell."
        if f == 2:
            d = datetime.datetime.strptime(a[1], "%d/%m/%Y")
            if d.day <= 12:
                return None, "Day and month are ambiguous."
            a[1] = d.date().isoformat()
        if f == 3:
            if not re.fullmatch(r"[0-9]+,[0-9]{2}", a[1]):
                return None, "Amount must have exactly two decimal places."
            a[1] = a[1].replace(",", ".")
        if f == 7:
            if len(a[0]) == 6:
                return None, "Identifier already has six digits."
            if len(a[0]) > 6:
                return None, "Cannot restore a numeric ID safely."
            a[0] = a[0].zfill(6)
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows([h, a])
        normalized = out.getvalue().removesuffix("\n")
        if list(csv.reader(io.StringIO(normalized), strict=True)) != [h, a]:
            return None, "Output failed the cell preservation check."
        return (
            normalized,
            "Headers match · 1 row preserved · required cells present",
        )
    except (csv.Error, ValueError, ArithmeticError, IndexError):
        return None, "Malformed or ambiguous value. Manual review required."


def investigate(t, memory, usage=None):
    start = time.perf_counter_ns()
    r = memory or rule(t)
    steps = [
        (
            "Context search",
            f"Recalled {r['code']} from #{r['source']}"
            if memory
            else "No approved match",
        )
    ]
    if not memory:
        steps += [
            ("Specialist handoff", "Atlas support playbook"),
            ("Inspect sample", t["topic"]),
            ("Select operation", r["fix"]),
        ]
    steps.append(("Test on copy", r["fix"]))
    out, note = verify(t, r)
    status = "Escalated" if not out else "Reused" if memory else "Verified"
    steps.append((status, note))
    return dict(
        rule=r,
        output=out,
        note=note,
        status=status,
        trace=steps,
        recalled=bool(memory),
        us=(time.perf_counter_ns() - start) / 1000,
        usage=usage,
    )


def bench():
    records = []
    for shared in [False, True]:
        bank = {}
        for t in TICKETS.values():
            start = time.perf_counter_ns()
            result = investigate(t, bank.get(t["topic"]) if shared else None)
            elapsed = (time.perf_counter_ns() - start) / 1000
            if result["output"]:
                bank.setdefault(t["topic"], result["rule"])
            records.append(
                dict(
                    ticket=t["id"],
                    arm="Shared" if shared else "Isolated",
                    outcome=result["status"],
                    steps=len(result["trace"]),
                    microseconds=round(elapsed, 2),
                    tokens=None,
                )
            )
    return records


def classify_sample(raw, *, six_digit_ids=False):
    """Test all operations on copies without receiving a topic or ticket ID."""
    matches = []
    for topic, *_ in RULES:
        sample = {"id": 0, "topic": topic, "version": "v2", "raw": raw}
        candidate = rule(sample)
        output, _ = verify(sample, candidate)
        if output is not None and (candidate["op"] != 7 or six_digit_ids):
            matches.append(
                dict(code=candidate["code"], fix=candidate["fix"], output=output)
            )
    # Preserve overlaps for review. A single repair must satisfy the whole
    # requested schema, even when the operation itself only fixes a delimiter.
    if six_digit_ids and len(matches) == 1:
        _, row = csv.reader(io.StringIO(matches[0]["output"]), strict=True)
        if len(row[0]) != 6:
            matches.clear()
    return dict(
        checked=len(RULES),
        matches=len(matches),
        candidate=matches[0] if len(matches) == 1 else None,
    )
