import unittest

from cloud import ident
from engine import TICKETS, rule, verify


class TestOutput(unittest.TestCase):
    def test_exact_output(self):
        self.assertEqual(set(TICKETS), set(range(101, 149)))
        for ticket, t in TICKETS.items():
            with self.subTest(ticket=ticket):
                family, i = divmod(ticket - 101, 6)
                out, _ = verify(t, rule(t))
                if i in (2, 5):
                    self.assertIsNone(out)
                    continue
                city = ["Pune", "Kanpur", "", "Lucknow", "Jaipur"][i]
                position = [0, 1, None, 2, 3][i]
                expected = f"id,city,qty\n{ticket},{city},09"
                if family == 1:
                    expected = f'id,city,qty\n{ticket},"{city}, IN",05'
                elif family == 2:
                    expected = f"id,date\n{ticket},2026-04-{15 + position}"
                elif family == 3:
                    expected = f"id,amount\n{ticket},12.0{position}"
                elif family == 7:
                    expected = f"id,city,qty\n{ticket:06},{city},09"
                self.assertEqual(out, expected)

    def test_invalid_values(self):
        for k, raw in [
            (101, "id;city;qty\nxx;Pune;09"),
            (101, "id;city;qty\n101; ;09"),
            (101, "id;city;qty\n101;Pune;1.1"),
            (107, 'id,city,qty\n107,"Pune, IN,05'),
            (107, "id,city,qty\n107,Pune,05"),
            (119, "id;amount\n119;1E-2"),
            (119, "id;amount\n119;NaN"),
            (119, "id;amount\n119;1_2,00"),
        ]:
            with self.subTest(raw=raw):
                self.assertIsNone(
                    verify(dict(TICKETS[k], raw=raw), rule(TICKETS[k]))[0]
                )

    def test_remote_identifiers(self):
        self.assertIsNone(ident({"metadata": {"id": "foreign"}}, "id"))
        self.assertIsNone(ident([{"id": 1}, {"id": 2}], "id"))
        self.assertIsNone(ident({"id": "a", "data": {"id": "b"}}, "id"))
        self.assertEqual(ident({"result": {"memory_id": "m1"}}, "memory_id"), "m1")

    def test_replay_matrix(self):
        from evaluate import evaluate

        records = list(evaluate())
        self.assertEqual(len(records), 300)
        self.assertEqual(len({r["case"] for r in records}), 300)
        for row in records:
            self.assertTrue(row["passed"], row)
