"""Bounded database pool and transactional workspace persistence."""

import json
import time
from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.dialects.postgresql import insert as pg_insert


class StaleRevision(Exception):
    pass


def upgrade(connection):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    config.attributes["connection"] = connection
    connection.execute(sa.text("SELECT pg_advisory_xact_lock(927114)"))
    command.upgrade(config, "head")


def postgres_address(url: str):
    if not url.strip():
        raise RuntimeError(
            "DATABASE_URL is required. Configure PostgreSQL or start Docker Compose."
        )
    try:
        address = sa.engine.make_url(url.strip())
    except (sa.exc.ArgumentError, ValueError):
        raise RuntimeError("Invalid PostgreSQL DATABASE_URL") from None
    if (
        address.drivername not in ("postgres", "postgresql", "postgresql+psycopg")
        or not address.database
    ):
        raise RuntimeError("DATABASE_URL must specify a named PostgreSQL database")
    return address.set(drivername="postgresql+psycopg")


class Store:
    def __init__(self, url: str):
        self.engine = sa.create_engine(
            postgres_address(url),
            pool_size=4,
            max_overflow=2,
            pool_timeout=6,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 15},
        )
        try:
            with self.engine.begin() as conn:
                upgrade(conn)
            schema = sa.MetaData()
            self.workspace = sa.Table(
                "relay_workspace", schema, autoload_with=self.engine
            )
            self.decisions = sa.Table(
                "relay_decision", schema, autoload_with=self.engine
            )
        except Exception:
            self.engine.dispose()
            raise

    def ping(self):
        with self.engine.connect() as conn:
            conn.execute(sa.select(1))

    def read(self, sid):
        w, d = self.workspace, self.decisions
        with self.engine.begin() as db:
            # One snapshot for the workspace and its decision history.
            stmt = sa.select(w.c.rev, w.c.state).where(w.c.id == sid)
            stmt = stmt.with_for_update(read=True)
            row = db.execute(stmt).first()
            if row is None:
                return 0, dict(runs={}, bank={}, history=[])
            state = json.loads(row.state)
            state["decisions"] = list(
                db.scalars(
                    sa.select(d.c.payload)
                    .where(d.c.workspace == sid)
                    .order_by(d.c.sequence.desc())
                    .limit(100)
                )
            )
            return row.rev, state

    def save(self, sid, rev, state):
        w, d = self.workspace, self.decisions
        now = int(time.time())
        snapshot = state.copy()
        decisions = snapshot.pop("decisions", [])
        values = {"rev": rev + 1, "state": json.dumps(snapshot), "touched": now}
        with self.engine.begin() as db:
            if rev:
                stmt = w.update().where(w.c.id == sid, w.c.rev == rev).values(**values)
            else:
                stmt = (
                    pg_insert(w)
                    .values(id=sid, **values)
                    .on_conflict_do_nothing(index_elements=["id"])
                )
            if db.execute(stmt.returning(w.c.rev)).scalar_one_or_none() is None:
                raise StaleRevision()
            if decisions:
                latest = decisions[0]
                db.execute(
                    pg_insert(d)
                    .values(
                        workspace=sid,
                        sequence=rev + 1,
                        ticket=latest["ticket"],
                        run_id=latest["runId"],
                        payload=latest,
                    )
                    .on_conflict_do_nothing(index_elements=["workspace", "run_id"])
                )
                cutoff = (
                    sa.select(d.c.sequence)
                    .where(d.c.workspace == sid)
                    .order_by(d.c.sequence.desc())
                    .offset(99)
                    .limit(1)
                    .scalar_subquery()
                )
                db.execute(
                    d.delete().where(d.c.workspace == sid, d.c.sequence < cutoff)
                )
            else:
                db.execute(d.delete().where(d.c.workspace == sid))
            if not rev:
                db.execute(
                    w.delete().where(w.c.touched < now - 604800, ~w.c.id.like("live-%"))
                )

    def close(self):
        self.engine.dispose()
