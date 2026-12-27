import json
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor

import sqlalchemy as sa
from pg_fixture import isolated_database
from pydantic import ValidationError

from contracts import Proposal, Verdict
from storage import StaleRevision, Store, postgres_address


class TestStorage(unittest.TestCase):
    def setUp(self):
        self.url = self.enterContext(isolated_database())

    def test_postgres_required(self):
        for invalid in (
            "",
            "  ",
            "file:///tmp/workspace",
            "mysql://example/test",
            "postgresql://localhost",
            "bad",
        ):
            with self.assertRaises(RuntimeError):
                Store(invalid)
        for prefix in ("postgres", "postgresql", "postgresql+psycopg"):
            self.assertEqual(
                postgres_address(prefix + "://localhost/test").drivername,
                "postgresql+psycopg",
            )

    def test_old_release_is_upgraded_without_losing_evidence(self):
        state = dict(
            bank={},
            runs={},
            history=[],
            decisions=[
                dict(ticket=n, runId=str(uuid.uuid4())) for n in (103, 102, 101)
            ],
        )
        engine = sa.create_engine(self.url)
        self.addCleanup(engine.dispose)
        with engine.begin() as db:
            db.exec_driver_sql(
                "CREATE TABLE relay_workspace (id TEXT PRIMARY KEY, rev INTEGER, state TEXT, touched BIGINT)"
            )
            db.exec_driver_sql(
                "INSERT INTO relay_workspace VALUES(%s,%s,%s,%s)",
                ("old", 4, json.dumps(state), int(time.time())),
            )
        for _ in range(2):
            store = Store(self.url)
            try:
                self.assertEqual(store.read("old"), (4, state))
            finally:
                store.close()

    def test_one_of_two_writers_commits(self):
        store = Store(self.url)
        self.addCleanup(store.close)
        sid = str(uuid.uuid4())

        def writer(i):
            try:
                store.save(
                    sid, 0, dict(decisions=[dict(ticket=i, runId=str(uuid.uuid4()))])
                )
                return i
            except StaleRevision:
                return None

        with ThreadPoolExecutor(2) as pool:
            accepted = [n for n in pool.map(writer, (101, 102)) if n is not None]
        self.assertEqual(len(accepted), 1)
        rev, state = store.read(sid)
        self.assertEqual(rev, 1)
        self.assertEqual([d["ticket"] for d in state["decisions"]], accepted)
        store.save(sid, rev, {})
        self.assertEqual(store.read(sid)[1]["decisions"], [])

    def test_provider_validation(self):
        for op in (True, "3", -2, 8):
            with self.assertRaises(ValidationError):
                Proposal(op=op)
        with self.assertRaises(ValidationError):
            Verdict(test="true", reason="invalid type")
