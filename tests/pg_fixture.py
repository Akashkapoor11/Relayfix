"""A fresh PostgreSQL schema per test, including historical migration fixtures."""

import os
import uuid
from contextlib import contextmanager

import sqlalchemy as sa

from storage import postgres_address


@contextmanager
def isolated_database():
    url = postgres_address(
        os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL", "")
    )
    name = "relay_test_" + uuid.uuid4().hex
    engine = sa.create_engine(url, poolclass=sa.pool.NullPool)
    try:
        with engine.begin() as db:
            db.execute(sa.schema.CreateSchema(name))
        try:
            isolated = url.update_query_dict({"options": f"-csearch_path={name}"})
            yield isolated.render_as_string(hide_password=False)
        finally:
            with engine.begin() as db:
                db.execute(sa.schema.DropSchema(name, cascade=True))
    finally:
        engine.dispose()
